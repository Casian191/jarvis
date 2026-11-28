import json
import tempfile
import unittest
from pathlib import Path
from database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = Database('sqlite:///' + (Path(self.folder.name) / 'j.db').as_posix())

    def tearDown(self):
        self.db.engine.dispose()
        self.folder.cleanup()

    def test_json_memory_migration_keeps_old_file(self):
        old = Path(self.folder.name) / 'memory.json'
        old.write_text(json.dumps({'stadt': {'value': 'Knittelfeld', 'category': 'USER'}}), encoding='utf-8')
        self.assertEqual(self.db.import_json_memory(old), 1)
        self.assertEqual(self.db.memory_all()['stadt']['value'], 'Knittelfeld')
        self.assertFalse(old.exists())
        self.assertTrue((Path(self.folder.name) / 'memory.json.migrated').exists())
        self.assertEqual(self.db.import_json_memory(old), 0)

    def test_messages_per_session_and_limit(self):
        for number in range(25):
            self.db.add_message('a', 'user', str(number), 'iphone')
        self.db.add_message('b', 'user', 'andere Sitzung')
        recent = self.db.recent_messages('a', 20)
        self.assertEqual(len(recent), 20)
        self.assertEqual(recent[-1]['content'], '24')
        self.db.clear_messages('a')
        self.assertEqual(self.db.recent_messages('a'), [])
        self.assertEqual(len(self.db.recent_messages('b')), 1)

    def test_action_log(self):
        self.db.log_action('s', 'pc', 'open_app', {'app_name': 'notepad'}, {'status': 'started'})
        self.db.log_action('s', 'pc', 'open_app', {'app_name': 'x'}, {'error': 'nicht gefunden'}, approved=True)
        actions = self.db.actions()
        self.assertEqual(actions[0]['ok'], False)
        self.assertEqual(actions[0]['approved'], True)
        self.assertEqual(actions[1]['tool'], 'open_app')

    def test_settings(self):
        self.assertIsNone(self.db.setting_get('x'))
        self.db.setting_set('x', {'a': 1})
        self.db.setting_set('x', {'a': 2})
        self.assertEqual(self.db.setting_get('x'), {'a': 2})


if __name__ == '__main__':
    unittest.main()
