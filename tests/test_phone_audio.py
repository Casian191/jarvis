import tempfile
import unittest
import wave
from pathlib import Path
import linphone_jarvis
from unittest.mock import MagicMock,patch


class PhoneAudioTests(unittest.TestCase):
    def test_pause_without_new_rtp_bytes_triggers_processing(self):
        bot=object.__new__(linphone_jarvis.PhoneBot)
        bot.voiced=.5;bot.last_voice=0;bot.frames=bytearray(b'\0'*16000)
        bot.pool=MagicMock();bot.future=None
        bot.finish_speech(1,16000)
        bot.pool.submit.assert_called_once()
        self.assertEqual(bot.voiced,0)

    def test_caller_whitelist(self):
        self.assertTrue(linphone_jarvis.caller_allowed('mine','sip.linphone.org','sip:mine@sip.linphone.org'))
        self.assertFalse(linphone_jarvis.caller_allowed('other','sip.linphone.org','sip:mine@sip.linphone.org'))

    def test_live_wav_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.wav'
            with wave.open(str(path),'wb') as file:
                file.setnchannels(1);file.setsampwidth(2);file.setframerate(16000);file.writeframes(b'\0'*3200)
            offset,channels,rate=linphone_jarvis.pcm_header(path)
            self.assertEqual((channels,rate),(1,16000));self.assertGreaterEqual(offset,44)

    def test_profile_has_no_microphone_and_keeps_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'config'
            original='[proxy_0]\nreg_identity=sip:robot@sip.linphone.org\n[auth_info_0]\nusername=robot\nha1=test-old-hash\n'
            path.write_text(original)
            text=linphone_jarvis.make_config(path,folder,'sip:robot@sip.linphone.org',password='local-test-password')
            self.assertIn('use_files = 1',text)
            self.assertNotIn('local-test-password',text)
            self.assertNotIn('test-old-hash',text)
            self.assertEqual(path.read_text(),original)
