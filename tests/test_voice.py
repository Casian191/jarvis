import os
import unittest
from unittest.mock import patch, AsyncMock
from starlette.testclient import TestClient
import main


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.headers = {'Authorization': 'Bearer ' + main.TOKEN, 'Content-Type': 'audio/webm'}
        main.rate.clear()
        # Unabhängig von data/ai_choice.json und der echten .env testen.
        choice = patch('ai_provider.CHOICE', main.Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json')
        provider = patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'openai'})
        choice.start(); provider.start()
        self.addCleanup(choice.stop); self.addCleanup(provider.stop)

    def test_authentication(self):
        self.assertEqual(self.client.post('/api/transcribe', content=b'a' * 200).status_code, 401)

    def test_missing_key(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': ''}):
            self.assertEqual(self.client.post('/api/transcribe', headers=self.headers, content=b'a' * 200).status_code, 503)

    def test_audio_validation(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test'}):
            self.assertEqual(self.client.post('/api/transcribe', headers=self.headers, content=b'').status_code, 400)
            headers = dict(self.headers, **{'Content-Type': 'text/plain'})
            self.assertEqual(self.client.post('/api/transcribe', headers=headers, content=b'a' * 200).status_code, 415)

    def test_transcription(self):
        result = main.httpx.Response(200, json={'text': 'Hallo JARVIS'})
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test'}), patch('main.httpx.AsyncClient.post', new=AsyncMock(return_value=result)) as post:
            response = self.client.post('/api/transcribe', headers=self.headers, content=b'a' * 200)
            self.assertEqual(response.json(), {'text': 'Hallo JARVIS'})
            self.assertEqual(post.call_args.kwargs['data']['language'], 'de')

    def test_script_served(self):
        self.assertEqual(self.client.get('/voice.js').status_code, 200)

    def test_local_session_blocks_remote_and_cross_site(self):
        self.assertEqual(self.client.get('/api/local-session').status_code, 403)
        with TestClient(main.app, base_url='http://localhost', client=('127.0.0.1', 12345)) as local:
            self.assertEqual(local.get('/api/local-session', headers={'sec-fetch-site': 'cross-site'}).status_code, 403)
            response = local.get('/api/local-session', headers={'sec-fetch-site': 'same-origin'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['token'], main.TOKEN)
            self.assertEqual(response.headers['cache-control'], 'no-store')
