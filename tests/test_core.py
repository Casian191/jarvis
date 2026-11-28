import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import main
from database import Database


class CoreTests(unittest.TestCase):
    def test_memory_persists_updates_and_deletes(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            url = 'sqlite:///' + (Path(folder) / 'memory.db').as_posix()
            opened = []
            def fresh():
                opened.append(Database(url))
                return main.Memory(opened[-1])
            try:
                memory = fresh()
                memory.put('laptop', 'ASUS', 'DEVICES')
                memory.put('laptop', 'Gaming-PC', 'DEVICES')
                restored = fresh()
                self.assertEqual(restored.search('gaming')['laptop']['value'], 'Gaming-PC')
                self.assertEqual(len(restored.search()), 1)
                self.assertEqual(restored.delete('laptop'), {'deleted': True})
                self.assertEqual(fresh().search(), {})
                restored.put('app', 'YouTube')
                restored.clear()
                self.assertEqual(fresh().search(), {})
            finally:
                for database in opened:
                    database.engine.dispose()

    def test_secrets_rejected(self):
        with self.assertRaises(ValueError):
            main.Memory(Database('sqlite://')).put('api_key', 'secret')

    def test_validation(self):
        for name, args in [('shell', {}), ('open_app', {'path': 'bad'}), ('open_app', {'app_name': 1})]:
            with self.assertRaises(ValueError):
                main.execute(name, args, 'Hallo')

    def test_delete_permission(self):
        with self.assertRaises(ValueError):
            main.execute('memory_clear_all', {}, 'Hallo')

    def test_unsafe_urls(self):
        for url in ['file:///C:/Windows', 'javascript:alert(1)', 'https://user:pass@example.com']:
            with self.assertRaises(ValueError):
                main.open_url(url)

    def test_open_app_allowlist(self):
        with patch('main.discover_apps', return_value={'notepad': 'notepad.exe'}), patch('main.subprocess.Popen') as spawn:
            self.assertIn('error', main.open_app('unknown'))
            spawn.assert_not_called()
            main.open_app('notepad')
            spawn.assert_called_once_with(['notepad.exe'], shell=False)


if __name__ == '__main__':
    unittest.main()
