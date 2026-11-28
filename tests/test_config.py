import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import main


class ConfigTests(unittest.TestCase):
    def test_project_key_overrides_old_environment_key(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / '.env').write_text('GROQ_API_KEY=project-test-key\nJARVIS_HOST=127.0.0.1\n', encoding='utf-8-sig')
            with patch('main.ROOT', root), patch.dict(os.environ, {'GROQ_API_KEY':'old-test-key', 'JARVIS_HOST':'0.0.0.0'}):
                main.load_env()
                self.assertEqual(os.environ['GROQ_API_KEY'], 'project-test-key')
                self.assertEqual(os.environ['JARVIS_HOST'], '0.0.0.0')
