import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import native_voice
import pc_tools


class NativeTests(unittest.TestCase):
    def test_wake_word_boundaries(self):
        self.assertIsNone(native_voice.wake_text('Jarvisartig'))
        self.assertEqual(native_voice.wake_text('Hey Jarvis, öffne YouTube'), 'öffne YouTube')
        self.assertIsNone(native_voice.wake_text('Öffne YouTube'))

    def test_speech_cleanup(self):
        result = native_voice.clean_speech('**Hallo** https://example.com ```python\nprint(1)```')
        self.assertNotIn('https', result)
        self.assertNotIn('print(1)', result)
        self.assertIn('Hallo', result)

    def test_workspace_isolation(self):
        with tempfile.TemporaryDirectory() as folder, patch('pc_tools.WORKSPACE', Path(folder)):
            for path in ('../secret', '.env', 'sub/.secret'):
                with self.assertRaises(ValueError):
                    pc_tools.safe_path(path)
            pc_tools.write_file('projekt/hello.py', 'print("Hallo")')
            self.assertEqual(pc_tools.read_file('projekt/hello.py'), 'print("Hallo")')
            with self.assertRaises(ValueError):
                pc_tools.write_file('projekt/hello.py', 'replacement')
            self.assertEqual(pc_tools.read_file('projekt/hello.py'), 'print("Hallo")')
