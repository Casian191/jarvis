import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from starlette.testclient import TestClient
import main

OWNER = {'Authorization': 'Bearer ' + main.TOKEN}


def reply(content=None, tool_calls=None):
    message = {'role': 'assistant', 'content': content}
    if tool_calls:
        message['tool_calls'] = tool_calls
    return main.httpx.Response(200, json={'choices': [{'message': message}]})


class MemoryPageTests(unittest.TestCase):
    def setUp(self):
        main.rate.clear()
        main.memory.clear()
        self.client = TestClient(main.app)
        self.addCleanup(main.memory.clear)

    def test_create_search_edit_delete(self):
        self.assertEqual(self.client.post('/api/memory', headers=OWNER, json={'key': 'wohnort', 'value': 'Knittelfeld'}).status_code, 200)
        self.client.post('/api/memory', headers=OWNER, json={'key': 'projekt', 'value': 'Minecraft-Mod', 'category': 'projekte'})
        found = self.client.get('/api/memory?q=knittel', headers=OWNER).json()
        self.assertEqual([item['key'] for item in found], ['wohnort'])
        self.client.post('/api/memory', headers=OWNER, json={'key': 'wohnort', 'value': 'Graz'})
        self.assertEqual(main.memory.search()['wohnort']['value'], 'Graz')
        self.assertEqual(main.memory.search()['projekt']['category'], 'PROJEKTE')
        self.assertEqual(self.client.post('/api/memory/delete', headers=OWNER, json={'key': 'wohnort'}).status_code, 200)
        self.assertEqual(self.client.post('/api/memory/delete', headers=OWNER, json={'key': 'wohnort'}).status_code, 404)

    def test_secrets_are_rejected(self):
        self.assertEqual(self.client.post('/api/memory', headers=OWNER, json={'key': 'groq api key', 'value': 'gsk_123'}).status_code, 400)
        result = self.client.post('/api/memory/import', headers=OWNER, json={'memories': {'mail': {'value': 'passwort 1234'}}})
        self.assertEqual(result.status_code, 400)

    def test_export_import_roundtrip(self):
        main.memory.put('lieblingsapp', 'YouTube')
        exported = self.client.get('/api/memory/export', headers=OWNER).json()
        self.assertEqual(exported['format'], 'jarvis-backup')
        main.memory.clear()
        result = self.client.post('/api/memory/import', headers=OWNER, json={'memories': exported})
        self.assertEqual(result.json()['imported'], 1)
        self.assertEqual(main.memory.search()['lieblingsapp']['value'], 'YouTube')
        again = self.client.post('/api/memory/import', headers=OWNER, json={'memories': exported})
        self.assertEqual(again.json()['imported'], 0)

    def test_old_memory_json_format_can_be_imported(self):
        result = self.client.post('/api/memory/import', headers=OWNER, json={'memories': {'stadt': {'value': 'Knittelfeld', 'category': 'USER'}}})
        self.assertEqual(result.json()['imported'], 1)

    def test_export_and_backups_are_owner_only(self):
        code = self.client.post('/api/devices/pair-code', headers=OWNER, json={'name': 'Handy', 'kind': 'android'}).json()['code']
        device = self.client.post('/api/devices/pair', json={'code': code}).json()
        self.addCleanup(main.db.device_remove, device['device_id'])
        phone = {'Authorization': 'Bearer ' + device['token']}
        self.assertEqual(self.client.get('/api/memory', headers=phone).status_code, 200)
        self.assertEqual(self.client.get('/api/memory/export', headers=phone).status_code, 403)
        self.assertEqual(self.client.post('/api/backups', headers=phone).status_code, 403)

    def test_backup_files_and_rotation(self):
        main.memory.put('test', 'Sicherung')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            with patch('main.BACKUP_DIR', Path(folder)):
                for _ in range(3):
                    self.assertEqual(self.client.post('/api/backups', headers=OWNER).status_code, 200)
                    main.time.sleep(1.05)
                names = [b['name'] for b in self.client.get('/api/backups', headers=OWNER).json()]
                self.assertEqual(len(names), 3)
                data = json.loads((Path(folder) / names[0]).read_text(encoding='utf-8'))
                self.assertEqual(data['memories'][0]['value'], 'Sicherung')
                self.assertTrue(list(Path(folder).glob('jarvis-*.db')))
                main.db.backup(folder, keep=2)
                self.assertEqual(len(list(Path(folder).glob('jarvis-*.json'))), 2)


class ForgetThatTests(unittest.TestCase):
    def setUp(self):
        main.rate.clear()
        main.memory.clear()
        self.addCleanup(main.memory.clear)
        choice = patch('ai_provider.CHOICE', Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json')
        env = patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'groq', 'GROQ_API_KEY': 'test'})
        choice.start(); env.start()
        self.addCleanup(choice.stop); self.addCleanup(env.stop)

    def test_forget_that_removes_last_saved_memory(self):
        client = TestClient(main.app)
        save = [{'id': 'c1', 'type': 'function', 'function': {'name': 'memory_create', 'arguments': '{"key": "lieblingsfarbe", "value": "blau"}'}}]
        with patch('main.httpx.AsyncClient.post', new=AsyncMock(side_effect=[reply(None, save), reply('Gemerkt, Sir.')])):
            client.post('/api/chat', headers=OWNER, json={'text': 'Merk dir, meine Lieblingsfarbe ist blau', 'session': 'forget-test'})
        self.assertIn('lieblingsfarbe', main.memory.search())
        with patch('main.httpx.AsyncClient.post', new=AsyncMock()) as ai:
            result = client.post('/api/chat', headers=OWNER, json={'text': 'JARVIS, vergiss das!', 'session': 'forget-test'}).json()
            ai.assert_not_called()
        self.assertIn('lieblingsfarbe', result['answer'])
        self.assertNotIn('lieblingsfarbe', main.memory.search())
        main.forget_session('forget-test')


if __name__ == '__main__':
    unittest.main()
