import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from starlette.testclient import TestClient
import linphone_jarvis
import main
import phone_status
import remote_pc

OWNER = {'Authorization': 'Bearer ' + main.TOKEN}


def bot_with(server):
    bot = object.__new__(linphone_jarvis.PhoneBot)
    bot.server, bot.sleeping, bot.session = server, False, 'phone-test'
    return bot


def fake_server(texts, answer='Gern, Sir.'):
    """Simuliert den JARVIS-Server für den Telefon-Agent."""
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == '/api/transcribe':
            return httpx.Response(200, json={'text': texts.pop(0)})
        if request.url.path == '/api/stop':
            return httpx.Response(200, json={'stopped': True})
        if request.url.path == '/api/chat':
            body = json.loads(request.content)
            assert body['input_device'] == 'iphone'
            return httpx.Response(200, json={'answer': answer, 'actions': []})
        return httpx.Response(404)
    return {'base': 'https://jarvis.test', 'token': 'geraet', 'transport': httpx.MockTransport(handler), 'remote': True}, calls


class PhoneTurnTests(unittest.TestCase):
    def test_question_goes_to_server(self):
        server, calls = fake_server(['Wie spät ist es?'])
        result = asyncio.run(bot_with(server).api_turn(b'wav'))
        self.assertEqual(result, 'Gern, Sir.')
        self.assertEqual(calls, ['/api/transcribe', '/api/chat'])

    def test_stop_in_call(self):
        server, calls = fake_server(['Stopp, JARVIS!'])
        self.assertEqual(asyncio.run(bot_with(server).api_turn(b'wav')), 'Alles gestoppt, Sir.')
        self.assertIn('/api/stop', calls)
        self.assertNotIn('/api/chat', calls)

    def test_hangup(self):
        server, _ = fake_server(['Leg auf.'])
        self.assertEqual(asyncio.run(bot_with(server).api_turn(b'wav')), ('hangup', None))

    def test_sleep_in_call(self):
        server, calls = fake_server(['JARVIS, Ruhemodus', 'Öffne Chrome'])
        bot = bot_with(server)
        asyncio.run(bot.api_turn(b'wav'))
        self.assertTrue(bot.sleeping)
        self.assertIsNone(asyncio.run(bot.api_turn(b'wav')))
        self.assertNotIn('/api/chat', calls)


class PhoneBackendTests(unittest.TestCase):
    def test_paired_config_uses_remote_server(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'phone.json'
            path.write_text(json.dumps({'server': 'https://jarvis.test', 'token': 't', 'device_id': 'd'}), encoding='utf-8')
            with patch('linphone_jarvis.PHONE_CONFIG', path):
                target = linphone_jarvis.backend()
        self.assertTrue(target['remote'])
        self.assertEqual(target['base'], 'https://jarvis.test')

    def test_unpaired_remote_url_is_rejected(self):
        with patch('linphone_jarvis.PHONE_CONFIG', Path('gibt-es-nicht.json')), \
             patch.dict('os.environ', {'JARVIS_PHONE_BACKEND_URL': 'https://fremd.example'}):
            with self.assertRaises(RuntimeError):
                linphone_jarvis.backend()

    def test_local_mode_without_pairing(self):
        with patch('linphone_jarvis.PHONE_CONFIG', Path('gibt-es-nicht.json')), patch.dict('os.environ', {'JARVIS_PHONE_BACKEND_URL': ''}):
            self.assertFalse(linphone_jarvis.backend()['remote'])


class ServerPhoneTests(unittest.TestCase):
    def test_phone_status_endpoint(self):
        client = TestClient(main.app)
        with tempfile.TemporaryDirectory() as folder, patch('phone_status.PATH', Path(folder) / 'status.json'):
            self.assertEqual(client.post('/api/phone/status', json={'state': 'listening'}).status_code, 401)
            self.assertEqual(client.post('/api/phone/status', headers=OWNER, json={'state': 'erfunden'}).status_code, 400)
            self.assertEqual(client.post('/api/phone/status', headers=OWNER, json={'state': 'listening'}).status_code, 200)
            self.assertEqual(phone_status.read()['state'], 'listening')

    def test_call_tool_runs_on_pc_agent(self):
        self.assertIn('internet_call_owner', remote_pc.PC_TOOLS)


if __name__ == '__main__':
    unittest.main()
