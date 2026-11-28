"""JARVIS Sprach-Client: „Hey JARVIS“ lokal erkennen und auf DIESEM Gerät antworten.

Ablauf:
  Schlafmodus  – nur das lokale Wake-Word-Modell hört zu. Es geht KEIN Audio ins Internet.
  „Hey JARVIS“ – Bestätigungston, dann wird die Frage aufgenommen.
  Verarbeitung – Aufnahme → JARVIS-Server (Spracherkennung über Groq) → Antwort → Sprachausgabe hier.
  Gespräch     – Folgefragen ohne erneutes „Hey JARVIS“, bis JARVIS_SLEEP_TIMEOUT Sekunden Stille sind.
  Einschlafen  – automatisch nach der Stille oder mit „JARVIS, schlafen“ / „JARVIS, Ruhemodus“.
  Unterbrechen – „Hey JARVIS“ während JARVIS spricht stoppt die Antwort und hört sofort zu.
  Not-Aus      – „Stopp JARVIS“ bricht alle laufenden Aufträge ab.

Start (Server läuft auf demselben PC):   python voice_client.py
Anderes Gerät koppeln:                   python voice_client.py --pair CODE --server https://…
Mikrofone anzeigen:                      python voice_client.py --list-mics
Ohne Wake-Word (Enter-Taste):            python voice_client.py --keyboard
Wake-Word-Modell einmalig laden:         python voice_client.py --setup
"""
import argparse
import io
import json
import math
import os
import queue
import socket
import struct
import sys
import tempfile
import threading
import time
import uuid
import wave
from pathlib import Path

import sleep_mode

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / 'data' / 'voice.json'
RATE = 16000
FRAME = 1280                     # 80 ms – Blockgröße, die openWakeWord erwartet
FRAMES_PER_SECOND = RATE / FRAME
# Virtuelle Mikrofone und Weiterleitungen auf das Windows-Standardgerät (das bei dir virtuell sein kann)
VIRTUAL_MICS = ('steam', 'virtual', 'cable', 'voicemeeter', 'stereo mix', 'stereomix', 'soundmapper',
                'primärer soundaufnahmetreiber', 'primary sound capture')
END_PHRASES = {'gespräch beenden', 'danke das wars', 'danke das war s', 'das wars', 'tschüss jarvis', 'tschüss'}


# --- Einstellungen ------------------------------------------------------
def load_env():
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.strip().startswith('#'):
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def number(name, default, low, high):
    try:
        value = float(os.environ.get(name, default))
    except ValueError:
        value = default
    return min(max(value, low), high)


def connection_settings():
    """Gekoppeltes Gerät (data/voice.json) oder lokal am Server-PC mit dem Haupt-Zugangscode."""
    if CONFIG.exists():
        data = json.loads(CONFIG.read_text(encoding='utf-8'))
        return data['server'], data['token']
    token = os.environ.get('JARVIS_TOKEN', '')
    if not token:
        raise SystemExit('Kein Zugang: entweder koppeln (--pair CODE --server …) oder JARVIS_TOKEN in .env setzen.')
    return os.environ.get('JARVIS_VOICE_SERVER', 'http://127.0.0.1:8000').rstrip('/'), token


# --- Audio-Hilfen -------------------------------------------------------
def rms(frame):
    count = len(frame) // 2
    if not count:
        return 0.0
    samples = struct.unpack('<%dh' % count, frame[:count * 2])
    return math.sqrt(sum(s * s for s in samples) / count)


def to_wav(frames):
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b''.join(frames))
    return buffer.getvalue()


def tone(frequencies, length=0.12, volume=0.25):
    """Kurzer Ton als WAV (Bestätigung / Einschlafen), ohne Zusatzdateien."""
    frames = []
    for frequency in frequencies:
        count = int(RATE * length)
        for i in range(count):
            fade = min(1.0, i / 400, (count - i) / 400)
            frames.append(struct.pack('<h', int(32767 * volume * fade * math.sin(2 * math.pi * frequency * i / RATE))))
    return to_wav(frames)


class Sounds:
    def __init__(self):
        self.wake_sound = tone((880, 1320))
        self.sleep_sound = tone((990, 660), 0.15)
        self.error_sound = tone((330,), 0.25)

    def play(self, data):
        if os.name == 'nt':
            import winsound
            winsound.PlaySound(data, winsound.SND_MEMORY)

    def wake(self):
        self.play(self.wake_sound)

    def sleep(self):
        self.play(self.sleep_sound)

    def error(self):
        self.play(self.error_sound)


# --- Mikrofon -----------------------------------------------------------
def choose_mic(preference=None):
    import sounddevice as sd
    inputs = [(index, device) for index, device in enumerate(sd.query_devices()) if device['max_input_channels'] > 0]
    if not inputs:
        raise SystemExit('Kein Mikrofon gefunden.')
    def usable(index):
        try:
            sd.check_input_settings(device=index, channels=1, dtype='int16', samplerate=RATE)
            return True
        except Exception:
            return False
    preference = (preference or os.environ.get('JARVIS_MIC', '')).strip()
    if preference:
        if preference.isdigit():
            return int(preference)
        for index, device in inputs:
            if preference.casefold() in device['name'].casefold() and usable(index):
                return index
        raise SystemExit('Mikrofon „' + preference + '“ nicht gefunden. Anzeigen: python voice_client.py --list-mics')
    default = sd.default.device[0]
    candidates = sorted(inputs, key=lambda item: item[0] != default)
    for index, device in candidates:
        if not any(word in device['name'].casefold() for word in VIRTUAL_MICS) and usable(index):
            return index
    raise SystemExit('Kein echtes Mikrofon mit 16 kHz gefunden. Mit --mic eines auswählen.')


class Microphone:
    """Liest das Mikrofon dauerhaft in 80-ms-Blöcken in eine Warteschlange (nur lokal im RAM)."""
    def __init__(self, device):
        import sounddevice as sd
        self.queue = queue.Queue(maxsize=400)
        self.stream = sd.RawInputStream(device=device, samplerate=RATE, channels=1, dtype='int16',
                                        blocksize=FRAME, callback=self._callback)
        self.stream.start()

    def _callback(self, data, frames, timing, status):
        try:
            self.queue.put_nowait(bytes(data))
        except queue.Full:
            pass

    def read(self, timeout=1.0):
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def read_nowait(self):
        try:
            return self.queue.get_nowait()
        except queue.Empty:
            return None

    def flush(self):
        while self.read_nowait() is not None:
            pass

    def close(self):
        self.stream.stop()
        self.stream.close()


class Recorder:
    """Nimmt eine Äußerung auf: Beginn bei Sprache, Ende nach ~1,2 s Pause, höchstens 30 s."""
    def __init__(self, microphone, threshold=None):
        self.mic = microphone
        self.threshold = threshold or number('JARVIS_MIC_THRESHOLD', 350, 50, 5000)

    def record(self, wait_seconds):
        pre, frames = [], []
        voiced, silence, started = 0, 0, False
        deadline = time.monotonic() + wait_seconds
        limit = int(30 * FRAMES_PER_SECOND)
        while True:
            frame = self.mic.read(timeout=0.5)
            if frame is None:
                if not started and time.monotonic() > deadline:
                    return None
                continue
            loud = rms(frame) > self.threshold
            if not started:
                pre = (pre + [frame])[-4:]
                if loud:
                    voiced += 1
                    if voiced >= 2:
                        started, frames = True, list(pre)
                else:
                    voiced = 0
                    if time.monotonic() > deadline:
                        return None
                continue
            frames.append(frame)
            silence = 0 if loud else silence + 1
            if silence >= int(1.2 * FRAMES_PER_SECOND) or len(frames) >= limit:
                return to_wav(frames)


# --- Wake-Word ----------------------------------------------------------
class OpenWakeWord:
    """Lokales „Hey JARVIS“ mit openWakeWord (ONNX). Läuft komplett auf diesem Gerät."""
    def __init__(self, threshold):
        try:
            import numpy
            from openwakeword.model import Model
        except ImportError:
            raise SystemExit('openWakeWord fehlt: python -m pip install openwakeword onnxruntime   '
                             '(oder ohne Wake-Word starten: python voice_client.py --keyboard)')
        self.numpy, self.threshold = numpy, threshold
        try:
            self.model = Model(wakeword_models=['hey_jarvis'], inference_framework='onnx')
        except Exception:
            raise SystemExit('Wake-Word-Modell fehlt. Einmalig laden: python voice_client.py --setup')

    def __call__(self, frame):
        scores = self.model.predict(self.numpy.frombuffer(frame, dtype=self.numpy.int16))
        return max(scores.values(), default=0) >= self.threshold

    def reset(self):
        self.model.reset()


class KeyboardWake:
    """Ersatz ohne Wake-Word: Enter drücken statt „Hey JARVIS“."""
    def __init__(self):
        self.event = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for _ in sys.stdin:
            self.event.set()

    def __call__(self, frame):
        if self.event.is_set():
            self.event.clear()
            return True
        return False

    def reset(self):
        self.event.clear()


# --- Wiedergabe ---------------------------------------------------------
class Player:
    """Spielt MP3 über Windows ab und kann jederzeit unterbrochen werden."""
    def play(self, audio, interrupted):
        if os.name != 'nt':
            raise RuntimeError('Sprachausgabe im Client ist derzeit für Windows eingerichtet.')
        import ctypes
        mci = ctypes.windll.winmm.mciSendStringW
        alias = 'jarvis_' + uuid.uuid4().hex
        handle, name = tempfile.mkstemp(suffix='.mp3')
        try:
            with os.fdopen(handle, 'wb') as file:
                file.write(audio)
            if mci(f'open "{name}" type mpegvideo alias {alias}', None, 0, None) or mci(f'play {alias}', None, 0, None):
                raise RuntimeError('Windows-Audiowiedergabe fehlgeschlagen.')
            status = ctypes.create_unicode_buffer(32)
            while True:
                mci(f'status {alias} mode', status, 32, None)
                if status.value != 'playing':
                    return True
                if interrupted():
                    mci(f'stop {alias}', None, 0, None)
                    return False
                time.sleep(0.04)
        finally:
            mci(f'close {alias}', None, 0, None)
            with_retry_unlink(name)


def with_retry_unlink(name):
    for _ in range(5):
        try:
            os.unlink(name)
            return
        except OSError:
            time.sleep(0.1)


# --- Verbindung zum JARVIS-Server ---------------------------------------
class ServerError(Exception):
    pass


class Backend:
    def __init__(self, server, token, session, device='pc'):
        import httpx
        verify = os.environ.get('JARVIS_SERVER_CA') or True
        self.client = httpx.Client(base_url=server, headers={'Authorization': 'Bearer ' + token}, timeout=120, verify=verify)
        self.session, self.device = session, device

    def _check(self, response):
        if response.status_code != 200:
            try:
                detail = response.json().get('detail', '')
            except ValueError:
                detail = ''
            raise ServerError(detail or 'JARVIS-Server meldet HTTP ' + str(response.status_code))
        return response

    def transcribe(self, wav):
        return self._check(self.client.post('/api/transcribe', content=wav, headers={'Content-Type': 'audio/wav'})).json().get('text', '').strip()

    def chat(self, text):
        return self._check(self.client.post('/api/chat', json={'text': text, 'session': self.session, 'input_device': self.device,
                                                                'output_device': self.device, 'spoken': True})).json()

    def speak(self, text):
        return self._check(self.client.post('/api/speak', json={'text': text[:4000]})).content

    def stop(self):
        return self._check(self.client.post('/api/stop')).json()


# --- Ablaufsteuerung (testbar, ohne echte Hardware) ---------------------
class VoiceLoop:
    def __init__(self, mic, wake, recorder, backend, player, sounds, sleep_timeout=45, log=print, clock=time.monotonic):
        self.mic, self.wake, self.recorder, self.backend = mic, wake, recorder, backend
        self.player, self.sounds, self.sleep_timeout = player, sounds, sleep_timeout
        self.log, self.clock = log, clock
        self.state, self.last_activity, self.running = 'sleep', 0.0, True

    def go_to_sleep(self, reason):
        self.state = 'sleep'
        self.sounds.sleep()
        self.wake.reset()
        self.mic.flush()
        self.log('Schlafmodus (' + reason + '). Ich höre nur auf „Hey JARVIS“ – lokal, ohne Internet.')

    def wake_up(self):
        self.state = 'active'
        self.last_activity = self.clock()
        self.mic.flush()
        self.sounds.wake()
        self.log('Ja, Sir? Ich höre zu …')

    def wait_for_wake(self):
        while self.running:
            frame = self.mic.read(timeout=1.0)
            if frame is not None and self.wake(frame):
                self.wake_up()
                return

    def barge_in(self):
        """Während JARVIS spricht: „Hey JARVIS“ unterbricht die Antwort."""
        while True:
            frame = self.mic.read_nowait()
            if frame is None:
                return False
            if self.wake(frame):
                return True

    def say(self, text):
        if not text:
            return True
        try:
            audio = self.backend.speak(text)
        except Exception as error:
            self.log('Sprachausgabe fehlgeschlagen: ' + str(error))
            self.sounds.error()
            return True
        completed = self.player.play(audio, self.barge_in)
        self.mic.flush()          # eigene Stimme aus dem Lautsprecher nicht als Frage aufnehmen
        self.wake.reset()
        return completed

    def handle(self, text):
        self.log('Sir: ' + text)
        spoken = sleep_mode.normalize(text)
        if sleep_mode.is_stop(text):
            try:
                self.backend.stop()
                self.say('Alles gestoppt, Sir.')
            except Exception as error:
                self.log('Stopp fehlgeschlagen: ' + str(error))
                self.sounds.error()
            return
        if sleep_mode.command(text) == 'sleep' or spoken in END_PHRASES:
            self.say('Sehr wohl, Sir.')
            self.go_to_sleep('auf Befehl')
            return
        if sleep_mode.command(text) == 'wake':
            self.say('Ja, Sir?')
            return
        try:
            result = self.backend.chat(text)
        except Exception as error:
            self.log('Fehler: ' + str(error))
            self.sounds.error()
            self.say(str(error)[:300])
            return
        answer = result.get('answer', '')
        if answer:
            self.log('JARVIS: ' + answer)
        if not self.say(answer):
            self.log('Unterbrochen – ich höre zu.')
            self.sounds.wake()
        if result.get('sleeping'):
            self.go_to_sleep('Server-Schlafmodus')

    def step(self):
        if self.state == 'sleep':
            self.wait_for_wake()
            return
        remaining = self.sleep_timeout - (self.clock() - self.last_activity)
        if remaining <= 0:
            self.go_to_sleep('keine Aktivität')
            return
        audio = self.recorder.record(remaining)
        if audio is None:
            self.go_to_sleep('keine Aktivität')
            return
        self.last_activity = self.clock()
        try:
            text = self.backend.transcribe(audio)
        except Exception as error:
            self.log('Spracherkennung fehlgeschlagen: ' + str(error))
            self.sounds.error()
            return
        if text:
            self.handle(text)
        self.last_activity = self.clock()

    def run(self):
        self.log('JARVIS-Sprach-Client bereit. Sagen Sie „Hey JARVIS“, Sir.')
        while self.running:
            self.step()


# --- Kommandozeile ------------------------------------------------------
def pair(code, server):
    import httpx
    from windows_agent import base_url
    url = base_url(server)
    response = httpx.post(url + '/api/devices/pair', json={'code': code}, timeout=15, verify=os.environ.get('JARVIS_SERVER_CA') or True)
    data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
    if response.status_code != 200:
        raise SystemExit('Kopplung fehlgeschlagen: ' + str(data.get('detail', response.status_code)))
    if data.get('role') != 'device':
        raise SystemExit('Für den Sprach-Client im Dashboard Rechte „Benutzen“ wählen (kein Agent, nicht nur ansehen).')
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({'server': url, 'token': data['token'], 'device_id': data['device_id']}), encoding='utf-8')
    print('Gekoppelt als „' + data['name'] + '“. Start mit: python voice_client.py')


def setup_models():
    try:
        import openwakeword.utils
    except ImportError:
        raise SystemExit('Zuerst installieren: python -m pip install openwakeword onnxruntime')
    openwakeword.utils.download_models(model_names=['hey_jarvis'])
    print('Wake-Word-Modell „hey_jarvis“ ist bereit.')


def main():
    os.chdir(ROOT)
    load_env()
    parser = argparse.ArgumentParser(description='JARVIS Sprach-Client mit „Hey JARVIS“')
    parser.add_argument('--pair', metavar='CODE')
    parser.add_argument('--server')
    parser.add_argument('--mic', help='Mikrofon-Nummer oder Teil des Namens')
    parser.add_argument('--list-mics', action='store_true')
    parser.add_argument('--keyboard', action='store_true', help='Enter statt Wake-Word')
    parser.add_argument('--setup', action='store_true', help='Wake-Word-Modell herunterladen')
    args = parser.parse_args()
    if args.list_mics:
        import sounddevice as sd
        for index, device in enumerate(sd.query_devices()):
            if device['max_input_channels'] > 0:
                print(index, device['name'])
        return
    if args.setup:
        setup_models()
        return
    if args.pair:
        if not args.server:
            raise SystemExit('Bitte zusätzlich --server https://… angeben.')
        pair(args.pair, args.server)
        return
    server, token = connection_settings()
    wake = KeyboardWake() if args.keyboard else OpenWakeWord(number('JARVIS_WAKE_THRESHOLD', 0.5, 0.1, 0.99))
    device = choose_mic(args.mic)
    import sounddevice as sd
    print('Mikrofon:', sd.query_devices(device)['name'])
    mic = Microphone(device)
    backend = Backend(server, token, 'voice-' + socket.gethostname().casefold())
    loop = VoiceLoop(mic, wake, Recorder(mic), backend, Player(), Sounds(), number('JARVIS_SLEEP_TIMEOUT', 45, 5, 3600))
    try:
        loop.run()
    except KeyboardInterrupt:
        print('Sprach-Client beendet.')
    finally:
        mic.close()


if __name__ == '__main__':
    main()
