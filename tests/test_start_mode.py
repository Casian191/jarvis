import tempfile
import unittest
from pathlib import Path
from start_mode import read_mode, save_mode


class StartModeTests(unittest.TestCase):
    def test_selection_persists(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'startup.json'
            self.assertEqual(read_mode(path), 'dashboard')
            save_mode(path, 'voice')
            self.assertEqual(read_mode(path), 'voice')
            with self.assertRaises(ValueError):
                save_mode(path, 'unknown')
