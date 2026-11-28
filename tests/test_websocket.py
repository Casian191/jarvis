import os
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from starlette.testclient import TestClient
import main


def reply(content=None, tool_calls=None):
    message = {'role': 'assistant', 'content': content}
    if tool_calls:
        message['tool_calls'] = tool_calls
    return main.httpx.Response(200, json={'choices': [{'message': message}]})


class WebSocketTests(unittest.TestCase):
    def setUp(self):
        main.rate.clear()
        choice = patch('ai_provider.CHOICE', Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json')
        env = patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'groq', 'GROQ_API_KEY': 'test'})
        choice.start(); env.start()
        self.addCleanup(choice.stop); self.addCleanup(env.stop)
        self.client = TestClient(main.app)

    def test_wrong_token_is_rejected(self):
        with self.client.websocket_connect('/ws') as ws:
            ws.send_json({'type': 'auth', 'token': 'falsch', 'device': 'iphone'})
            self.assertEqual(ws.receive_json()['status'], 401)

    def test_answer_returns_to_asking_device(self):
        with patch('main.httpx.AsyncClient.post', new=AsyncMock(return_value=reply('Guten Tag, Sir.'))):
            with self.client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'auth', 'token': main.TOKEN, 'device': 'iphone'})
                self.assertEqual(ws.receive_json(), {'type': 'ready', 'device': 'iphone'})
                ws.send_json({'type': 'ping'})
                self.assertEqual(ws.receive_json()['type'], 'pong')
                ws.send_json({'type': 'chat', 'id': 7, 'text': 'Hallo', 'session': 'ws-test'})
                answer = ws.receive_json()
        self.assertEqual(answer['type'], 'answer')
        self.assertEqual(answer['id'], 7)
        self.assertEqual(answer['answer'], 'Guten Tag, Sir.')
        main.forget_session('ws-test')

    def test_history_survives_restart_and_actions_are_logged(self):
        tool = [{'id': 'c1', 'type': 'function', 'function': {'name': 'memory_search', 'arguments': '{"query": ""}'}}]
        responses = [reply(None, tool), reply('Erledigt, Sir.')]
        with patch('main.httpx.AsyncClient.post', new=AsyncMock(side_effect=responses)):
            result = self.client.post('/api/chat', headers={'Authorization': 'Bearer ' + main.TOKEN},
                                      json={'text': 'Was weißt du?', 'session': 'persist-test', 'input_device': 'android'})
        self.assertEqual(result.status_code, 200)
        main.sessions.pop('persist-test', None)  # wie nach einem Neustart
        history = main.load_history('persist-test')
        self.assertEqual([m['content'] for m in history], ['Was weißt du?', 'Erledigt, Sir.'])
        logged = self.client.get('/api/actions', headers={'Authorization': 'Bearer ' + main.TOKEN}).json()
        self.assertEqual(logged[0]['tool'], 'memory_search')
        self.assertEqual(logged[0]['device'], 'android')
        main.forget_session('persist-test')
        self.assertEqual(main.load_history('persist-test'), [])

    def test_validation_errors_stay_readable(self):
        result = self.client.post('/api/chat', headers={'Authorization': 'Bearer ' + main.TOKEN}, json={'text': ''})
        self.assertEqual(result.status_code, 422)
        self.assertEqual(result.json()['detail'], 'Ungültige Anfragefelder.')
        self.assertEqual(result.headers['x-content-type-options'], 'nosniff')


if __name__ == '__main__':
    unittest.main()
