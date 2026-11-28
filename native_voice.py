"""Direkte Sprachbedienung ohne Browser; verwendet die gemeinsame Tool-API."""
import argparse
import asyncio
import io
import math
import os
import re
import struct
import wave
from collections import deque
import httpx
import sleep_mode
import ai_provider


def wake_text(text):
    match = re.search(r'\bjarvis\b[,.!]?\s*', text, re.I)
    return text[match.end():].strip() if match else None


def clean_speech(text):
    text = re.sub(r'```.*?```', 'Den Code habe ich im Arbeitsordner vorbereitet.', text, flags=re.S)
    return re.sub(r'[*_`#>|]', '', re.sub(r'https?://\S+', '', text)).strip()[:2000]


class Voice:
    def __init__(self, device=None):
        import sounddevice as sd
        import speech_output
        self.sd, self.device = sd, device
        self.sample_rate = int(sd.query_devices(device, 'input')['default_samplerate'])
        sd.check_input_settings(device=device, channels=1, dtype='int16', samplerate=self.sample_rate)

    def speak(self, text):
        import tempfile
        import ctypes
        import uuid
        from concurrent.futures import ThreadPoolExecutor
        import speech_output
        text = clean_speech(text)
        if not text:
            return
        if os.name != 'nt':
            raise RuntimeError('Direkte Conrad-Wiedergabe benötigt Windows. Auf anderen Systemen Dashboard nutzen.')
        # A separate thread owns its event loop; conversation already has one.
        with ThreadPoolExecutor(max_workers=1) as worker:
            audio = worker.submit(lambda: asyncio.run(speech_output.synthesize(text))).result()
        filename = None
        alias = 'jarvis_' + uuid.uuid4().hex
        mci = ctypes.windll.winmm.mciSendStringW
        def command(value):
            code = mci(value, None, 0, None)
            if code:
                raise RuntimeError('Windows-Audiowiedergabe fehlgeschlagen.')
        try:
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as file:
                file.write(audio)
                filename = file.name
            command(f'open "{filename}" type mpegvideo alias {alias}')
            command(f'play {alias} wait')
        finally:
            mci('close ' + alias, None, 0, None)
            if filename:
                os.unlink(filename)

    def record(self, seconds=30):
        block = self.sample_rate // 10
        pre = deque(maxlen=5)
        frames, voiced, silence, started = [], 0, 0, False
        threshold = float(os.environ.get('JARVIS_MIC_THRESHOLD', '350'))
        with self.sd.RawInputStream(device=self.device, samplerate=self.sample_rate, channels=1, dtype='int16', blocksize=block) as stream:
            for _ in range(seconds * 10):
                raw, overflow = stream.read(block)
                if overflow:
                    raise RuntimeError('Mikrofonaufnahme unterbrochen.')
                data = bytes(raw)
                samples = struct.unpack('<' + 'h' * (len(data) // 2), data)
                rms = math.sqrt(sum(x*x for x in samples) / len(samples))
                if rms > threshold:
                    voiced += 1
                    if not started:
                        frames.extend(pre)
                        started = True
                    silence = 0
                elif started:
                    silence += 1
                if started:
                    frames.append(data)
                    if silence >= 14:
                        break
                else:
                    pre.append(data)
        if voiced < 3:
            return None
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(self.sample_rate)
            wav.writeframes(b''.join(frames))
        return buffer.getvalue()


async def conversation(backend, args, voice):
    transport = httpx.ASGITransport(app=backend.app)
    async with httpx.AsyncClient(transport=transport, base_url='http://localhost', headers={'Authorization': 'Bearer ' + backend.TOKEN}) as client:
        voice.speak('Willkommen zurück, Sir. Ich bin bereit.')
        sleeping = False
        while True:
            print('JARVIS schläft; wartet auf Weckbefehl …' if sleeping else 'JARVIS hört zu …', flush=True)
            audio = voice.record()
            if not audio:
                continue
            response = await client.post('/api/transcribe', content=audio, headers={'Content-Type': 'audio/wav'})
            if response.status_code != 200:
                message = response.json().get('detail', 'Spracherkennung fehlgeschlagen.')
                print(message)
                voice.speak(message)
                return
            text = response.json()['text'].strip()
            mode = sleep_mode.command(text)
            if mode == 'sleep':
                if not sleeping:
                    voice.speak('Sehr wohl, Sir. Ich warte auf Aufwachen, JARVIS.')
                sleeping = True
                backend.pending_actions.pop('native', None)
                continue
            if sleeping and mode != 'wake':
                continue
            if mode == 'wake':
                sleeping = False
                import wake_dashboard
                try:
                    wake_dashboard.open_dashboard()
                    voice.speak('Ich bin da, Sir.')
                except ValueError as error:
                    voice.speak(str(error))
                return
            if args.wake:
                text = wake_text(text)
                if text is None:
                    continue
                text = text or 'Bist du bereit?'
            if not text:
                continue
            command = text.casefold().strip(' .!?')
            if command in ('beenden', 'gespräch beenden', 'tschüss', 'jarvis beenden'):
                voice.speak('Bis bald, Sir.')
                return
            if command in ('neues gespräch', 'reset'):
                backend.sessions.pop('native', None)
                voice.speak('Ein neues Gespräch. Mein Gedächtnis bleibt erhalten.')
                continue
            print('Anfrage erkannt. Ich arbeite daran …', flush=True)
            result = await client.post('/api/chat', json={'text': text, 'session': 'native', 'execution_device': args.device, 'spoken': True})
            answer = result.json().get('answer') if result.status_code == 200 else result.json().get('detail', 'Anfrage fehlgeschlagen.')
            if answer:
                voice.speak(answer)


def run(backend):
    parser = argparse.ArgumentParser(description='JARVIS: direkt sprechen, ohne Browser')
    parser.add_argument('--voice', action='store_true', help='Sprache ist bereits Standard')
    parser.add_argument('--wake', action='store_true', help='Nur Äußerungen mit Jarvis beantworten; Cloud-STT, kein lokales Wake Word')
    parser.add_argument('--list-audio', action='store_true')
    parser.add_argument('--mic', type=int, help='Mikrofongeräte-ID')
    parser.add_argument('--device', choices=['pc', 'fire_tv', 'iphone', 'quest'], default='pc')
    args = parser.parse_args()
    if args.list_audio:
        import sounddevice
        print(sounddevice.query_devices())
        return
    ai = ai_provider.settings()
    if not ai['key']:
        raise SystemExit(ai['key_var']+' in .env eintragen.')
    try:
        response = httpx.get(ai['base']+'/models', headers={'Authorization': 'Bearer ' + ai['key']}, timeout=15)
    except httpx.HTTPError:
        raise SystemExit('KI-Anbieter ist nicht erreichbar. Internetverbindung prüfen.')
    if response.status_code == 401:
        raise SystemExit('KI-API-Key ist ungültig. Schlüssel in .env prüfen.')
    if response.status_code != 200:
        raise SystemExit(f'KI-Verbindung fehlgeschlagen (HTTP {response.status_code}).')
    model = ai['chat']
    if model not in {item['id'] for item in response.json().get('data', [])}:
        raise SystemExit('Konfiguriertes KI-Modell ist nicht verfügbar. Modelleinstellung prüfen.')
    voice = None
    try:
        voice = Voice(args.mic)
        asyncio.run(conversation(backend, args, voice))
    except KeyboardInterrupt:
        print('JARVIS beendet.')
    except ImportError:
        raise SystemExit('Sprachpakete fehlen: python -m pip install -r requirements.txt')
    except Exception:
        raise SystemExit('Sprachbetrieb fehlgeschlagen. Internet für Conrad-Stimme, Mikrofonrechte und Audiogerät prüfen. Geräte anzeigen: python main.py --list-audio')
    finally:
        pass
