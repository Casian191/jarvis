import os
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from starlette.testclient import TestClient
import emotions
import main

OWNER = {'Authorization': 'Bearer ' + main.TOKEN}


class EmotionLogicTests(unittest.TestCase):
    def test_extract_removes_tag(self):
        moods = emotions.DEFAULTS
        self.assertEqual(emotions.extract('[freude] Guten Morgen, Sir.', moods), ('Guten Morgen, Sir.', 'freude'))
        self.assertEqual(emotions.extract('[[Sorge]]: Achtung, Sir.', moods), ('Achtung, Sir.', 'sorge'))
        self.assertEqual(emotions.extract('Ohne Tag, Sir.', moods), ('Ohne Tag, Sir.', 'neutral'))
        self.assertEqual(emotions.extract('[erfunden] Hallo, Sir.', moods), ('Hallo, Sir.', 'neutral'))

    def test_validation(self):
        with self.assertRaises(ValueError):
            emotions.validate([{'name': 'freude', 'color': '#ffcc00'}])  # neutral fehlt
        with self.assertRaises(ValueError):
            emotions.validate([{'name': 'neutral', 'color': 'rot'}])
        with self.assertRaises(ValueError):
            emotions.validate([{'name': 'zwei worte', 'color': '#ffffff'}, {'name': 'neutral', 'color': '#000000'}])
        clean = emotions.validate([{'name': 'Neutral', 'color': '#FF5C2A'}, {'name': 'wut', 'color': '#ff0000', 'description': 'ärgerlich'}])
        self.assertEqual(clean[0], {'name': 'neutral', 'color': '#ff5c2a', 'description': ''})

    def test_prompt_lists_all_emotions(self):
        hint = emotions.prompt_hint(emotions.DEFAULTS)
        for item in emotions.DEFAULTS:
            self.assertIn(item['name'], hint)


class EmotionApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.rate.clear()
        self.addCleanup(lambda: main.db.setting_set('emotions', [dict(i) for i in emotions.DEFAULTS]))

    def test_create_own_emotions(self):
        own = [{'name': 'neutral', 'color': '#ff5c2a', 'description': ''},
               {'name': 'begeistert', 'color': '#ff00ff', 'description': 'wenn Sir etwas Großes schafft'}]
        saved = self.client.post('/api/emotions', headers=OWNER, json={'emotions': own})
        self.assertEqual(saved.status_code, 200)
        self.assertEqual([e['name'] for e in self.client.get('/api/emotions', headers=OWNER).json()], ['neutral', 'begeistert'])
        bad = self.client.post('/api/emotions', headers=OWNER, json={'emotions': [{'name': 'x', 'color': '#zzzzzz'}]})
        self.assertEqual(bad.status_code, 400)
        reset = self.client.post('/api/emotions/reset', headers=OWNER)
        self.assertEqual(len(reset.json()), len(emotions.DEFAULTS))

    def test_only_owner_can_edit(self):
        code = self.client.post('/api/devices/pair-code', headers=OWNER, json={'name': 'Handy', 'kind': 'android'}).json()['code']
        phone = self.client.post('/api/devices/pair', json={'code': code}).json()
        self.addCleanup(main.db.device_remove, phone['device_id'])
        headers = {'Authorization': 'Bearer ' + phone['token']}
        self.assertEqual(self.client.get('/api/emotions', headers=headers).status_code, 200)
        self.assertEqual(self.client.post('/api/emotions', headers=headers, json={'emotions': []}).status_code, 403)

    def test_chat_returns_emotion_without_tag(self):
        reply = main.httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': '[humor] Das war ein Scherz, Sir.'}}]})
        with patch('ai_provider.CHOICE', Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json'), \
             patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'groq', 'GROQ_API_KEY': 'test'}), \
             patch('main.httpx.AsyncClient.post', new=AsyncMock(return_value=reply)) as post:
            result = self.client.post('/api/chat', headers=OWNER, json={'text': 'Erzähl einen Witz', 'session': 'emo-test'}).json()
            system_prompt = post.call_args.kwargs['json']['messages'][0]['content']
        self.assertEqual(result['emotion'], 'humor')
        self.assertEqual(result['answer'], 'Das war ein Scherz, Sir.')
        self.assertIn('[neutral]', system_prompt)
        main.forget_session('emo-test')

    def test_dashboard_has_editor(self):
        html = self.client.get('/').text
        self.assertIn('id="emoDlg"', html)
        self.assertEqual(self.client.get('/emotions.js').status_code, 200)


if __name__ == '__main__':
    unittest.main()
