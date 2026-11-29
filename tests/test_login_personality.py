import os
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from starlette.testclient import TestClient
import access
import main


class PasswordLoginTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.login_guard.failures.clear()
        main.db.setting_set('owner_password', access.hash_password('Mein Jarvis wohnt in Knittelfeld!'))
        self.addCleanup(lambda: main.db.setting_set('owner_password', None))
        self.addCleanup(main.login_guard.failures.clear)

    def test_login_creates_owner_access(self):
        self.assertTrue(self.client.get('/api/login').json()['password_login'])
        result = self.client.post('/api/login', json={'password': 'Mein Jarvis wohnt in Knittelfeld!', 'device': 'iPhone'})
        self.assertEqual(result.status_code, 200)
        token = result.json()['token']
        self.addCleanup(main.db.device_remove, result.json()['device_id'])
        headers = {'Authorization': 'Bearer ' + token}
        self.assertEqual(self.client.get('/api/status', headers=headers).json()['me']['role'], 'owner')
        self.assertEqual(self.client.get('/api/memory/export', headers=headers).status_code, 200)

    def test_wrong_password_and_lockout(self):
        with patch('main.asyncio.sleep', new=AsyncMock()):
            for _ in range(5):
                self.assertEqual(self.client.post('/api/login', json={'password': 'falsch-falsch'}).status_code, 401)
            locked = self.client.post('/api/login', json={'password': 'Mein Jarvis wohnt in Knittelfeld!'})
        self.assertEqual(locked.status_code, 429)

    def test_password_is_only_stored_as_hash(self):
        stored = main.db.setting_get('owner_password')
        self.assertNotIn('Knittelfeld', str(stored))
        self.assertEqual(stored['scheme'], 'scrypt')

    def test_short_password_rejected(self):
        with self.assertRaises(ValueError):
            access.hash_password('kurz')

    def test_no_password_set(self):
        main.db.setting_set('owner_password', None)
        self.assertFalse(self.client.get('/api/login').json()['password_login'])
        self.assertEqual(self.client.post('/api/login', json={'password': 'egal-egal-egal'}).status_code, 400)


class PersonalityTests(unittest.TestCase):
    def test_film_style_personality_is_sent(self):
        main.rate.clear()
        reply = main.httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': '[neutral] **Erledigt**, Sir.'}}]})
        with patch('ai_provider.CHOICE', Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json'), \
             patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'groq', 'GROQ_API_KEY': 'test'}), \
             patch('main.httpx.AsyncClient.post', new=AsyncMock(return_value=reply)) as post:
            result = TestClient(main.app).post('/api/chat', headers={'Authorization': 'Bearer ' + main.TOKEN},
                                               json={'text': 'Status?', 'session': 'persona-test'}).json()
            prompt = post.call_args.kwargs['json']['messages'][0]['content']
        self.assertIn('britischen Butlers', prompt)
        self.assertIn('Aktuell bei Sir:', prompt)
        self.assertEqual(result['answer'], 'Erledigt, Sir.')
        main.forget_session('persona-test')


if __name__ == '__main__':
    unittest.main()
