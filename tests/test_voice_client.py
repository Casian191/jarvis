import unittest
import voice_client


class FakeMic:
    def __init__(self, frames=()):
        self.frames = list(frames)
        self.flushed = 0

    def read(self, timeout=1.0):
        return self.frames.pop(0) if self.frames else None

    def read_nowait(self):
        return self.frames.pop(0) if self.frames else None

    def flush(self):
        self.flushed += 1


class FakeWake:
    """Erkennt „Hey JARVIS“ bei jedem Block mit Inhalt b'WAKE'."""
    def __init__(self):
        self.resets = 0

    def __call__(self, frame):
        return frame == b'WAKE'

    def reset(self):
        self.resets += 1


class FakeRecorder:
    def __init__(self, results):
        self.results = list(results)
        self.waits = []

    def record(self, wait_seconds):
        self.waits.append(wait_seconds)
        return self.results.pop(0) if self.results else None


class FakeBackend:
    def __init__(self, texts, answer='Gern, Sir.', sleeping=False):
        self.texts = list(texts)
        self.answer, self.sleeping = answer, sleeping
        self.chats, self.spoken, self.stops = [], [], 0

    def transcribe(self, wav):
        return self.texts.pop(0)

    def chat(self, text):
        self.chats.append(text)
        return {'answer': self.answer, 'actions': [], 'sleeping': self.sleeping}

    def speak(self, text):
        self.spoken.append(text)
        return b'mp3'

    def stop(self):
        self.stops += 1
        return {'stopped': True}


class FakePlayer:
    def __init__(self, interrupt=False):
        self.interrupt, self.played = interrupt, 0

    def play(self, audio, interrupted):
        self.played += 1
        return not (self.interrupt and interrupted())


class FakeSounds:
    def __init__(self):
        self.events = []

    def wake(self):
        self.events.append('wake')

    def sleep(self):
        self.events.append('sleep')

    def error(self):
        self.events.append('error')


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make(texts=(), recordings=(), frames=(), player=None, **backend):
    clock = Clock()
    loop = voice_client.VoiceLoop(FakeMic(frames), FakeWake(), FakeRecorder(recordings), FakeBackend(texts, **backend),
                                  player or FakePlayer(), FakeSounds(), sleep_timeout=45, log=lambda text: None, clock=clock)
    return loop, clock


class VoiceLoopTests(unittest.TestCase):
    def test_sleeps_until_wake_word_without_server_traffic(self):
        loop, _ = make(frames=[b'leise', b'musik', b'WAKE'])
        loop.step()
        self.assertEqual(loop.state, 'active')
        self.assertEqual(loop.sounds.events, ['wake'])
        self.assertEqual(loop.backend.chats, [])

    def test_question_is_answered_on_this_device(self):
        loop, _ = make(texts=['Wie ist das Wetter in Knittelfeld?'], recordings=[b'wav'], frames=[b'WAKE'])
        loop.step(); loop.step()
        self.assertEqual(loop.backend.chats, ['Wie ist das Wetter in Knittelfeld?'])
        self.assertEqual(loop.backend.spoken, ['Gern, Sir.'])
        self.assertEqual(loop.player.played, 1)
        self.assertEqual(loop.state, 'active')

    def test_sleep_and_rest_commands(self):
        for command in ('JARVIS, schlafen.', 'JARVIS, Ruhemodus', 'Gespräch beenden'):
            loop, _ = make(texts=[command], recordings=[b'wav'], frames=[b'WAKE'])
            loop.step(); loop.step()
            self.assertEqual(loop.state, 'sleep', command)
            self.assertEqual(loop.backend.chats, [], command)

    def test_falls_asleep_after_inactivity(self):
        loop, clock = make(recordings=[None], frames=[b'WAKE'])
        loop.step()
        clock.now = 50
        loop.step()
        self.assertEqual(loop.state, 'sleep')
        self.assertEqual(loop.sounds.events, ['wake', 'sleep'])

    def test_recording_waits_only_for_remaining_time(self):
        loop, clock = make(recordings=[None], frames=[b'WAKE'])
        loop.step()
        clock.now = 30
        loop.step()
        self.assertAlmostEqual(loop.recorder.waits[0], 15)

    def test_stop_command_calls_emergency_stop(self):
        loop, _ = make(texts=['Stopp, JARVIS!'], recordings=[b'wav'], frames=[b'WAKE'])
        loop.step(); loop.step()
        self.assertEqual(loop.backend.stops, 1)
        self.assertEqual(loop.backend.chats, [])

    def test_wake_word_interrupts_answer(self):
        loop, _ = make(texts=['Erzähl mir etwas Langes'], recordings=[b'wav'], frames=[b'WAKE'], player=FakePlayer(interrupt=True))
        loop.step()
        loop.mic.frames = [b'rauschen', b'WAKE']
        loop.step()
        self.assertEqual(loop.sounds.events, ['wake', 'wake'])
        self.assertEqual(loop.state, 'active')

    def test_server_sleep_answer_puts_client_to_sleep(self):
        loop, _ = make(texts=['Geh schlafen bitte, ja?'], recordings=[b'wav'], frames=[b'WAKE'], sleeping=True)
        loop.step(); loop.step()
        self.assertEqual(loop.state, 'sleep')


class HelperTests(unittest.TestCase):
    def test_tones_are_wav(self):
        self.assertTrue(voice_client.tone((880,)).startswith(b'RIFF'))

    def test_rms(self):
        self.assertEqual(voice_client.rms(b'\x00\x00' * 10), 0.0)
        self.assertGreater(voice_client.rms(b'\xff\x7f' * 10), 30000)


if __name__ == '__main__':
    unittest.main()
