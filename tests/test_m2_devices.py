import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from starlette.testclient import TestClient
import main
import pc_tools
import remote_pc

OWNER = {'Authorization': 'Bearer ' + main.TOKEN}


def bearer(token):
    return {'Authorization': 'Bearer ' + token}


class PairingTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.rate.clear()
        main.pairing.failures.clear()

    def pair(self, name='Handy', kind='android', role='device'):
        code = self.client.post('/api/devices/pair-code', headers=OWNER, json={'name': name, 'kind': kind, 'role': role})
        self.assertEqual(code.status_code, 200, code.text)
        result = self.client.post('/api/devices/pair', json={'code': code.json()['code'][:5] + '-' + code.json()['code'][5:]})
        self.assertEqual(result.status_code, 200, result.text)
        self.addCleanup(main.db.device_remove, result.json()['device_id'])
        return result.json()

    def test_only_owner_creates_codes_and_codes_are_single_use(self):
        self.assertEqual(self.client.post('/api/devices/pair-code', json={'name': 'x', 'kind': 'android'}).status_code, 401)
        device = self.pair()
        self.assertEqual(self.client.post('/api/devices/pair-code', headers=bearer(device['token']),
                                          json={'name': 'x', 'kind': 'android'}).status_code, 403)
        code = self.client.post('/api/devices/pair-code', headers=OWNER, json={'name': 'Laptop', 'kind': 'laptop'}).json()['code']
        first = self.client.post('/api/devices/pair', json={'code': code})
        self.addCleanup(main.db.device_remove, first.json()['device_id'])
        self.assertEqual(self.client.post('/api/devices/pair', json={'code': code}).status_code, 403)

    def test_failed_attempts_are_limited(self):
        for _ in range(10):
            self.assertEqual(self.client.post('/api/devices/pair', json={'code': 'FALSCH1234'}).status_code, 403)
        detail = self.client.post('/api/devices/pair', json={'code': 'FALSCH1234'}).json()['detail']
        self.assertIn('Fehlversuche', detail)

    def test_roles(self):
        user = self.pair('Handy', 'android', 'device')
        viewer = self.pair('Fernseher', 'fire_tv', 'readonly')
        agent = self.pair('Heim-PC', 'pc_agent', 'device')
        self.assertEqual(agent['role'], 'agent')
        self.assertEqual(self.client.get('/api/status', headers=bearer(user['token'])).status_code, 200)
        viewer_status = self.client.get('/api/status', headers=bearer(viewer['token']))
        self.assertEqual(viewer_status.status_code, 200)
        self.assertEqual(viewer_status.json()['memory'], {})
        self.assertEqual(self.client.post('/api/chat', headers=bearer(viewer['token']), json={'text': 'Hallo'}).status_code, 403)
        self.assertEqual(self.client.get('/api/status', headers=bearer(agent['token'])).status_code, 403)
        self.assertEqual(self.client.post('/api/ai-settings', headers=bearer(user['token']), json={'provider': 'groq'}).status_code, 403)

    def test_revoke_removes_access(self):
        device = self.pair()
        self.assertEqual(self.client.post('/api/devices/revoke', headers=OWNER, json={'device_id': device['device_id']}).status_code, 200)
        self.assertEqual(self.client.get('/api/status', headers=bearer(device['token'])).status_code, 401)
        listed = self.client.get('/api/devices/registered', headers=OWNER).json()
        self.assertNotIn(device['device_id'], [d['id'] for d in listed])
        self.assertNotIn('token_hash', str(listed))


class StopTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.rate.clear()

    def test_stop_phrase_clears_pending_confirmation(self):
        main.pending_actions['stop-test'] = {'tool': 'pc_click', 'args': {'x': '1', 'y': '1'}, 'user': 'Klick', 'created': time.monotonic()}
        before = main.stop_generation
        result = self.client.post('/api/chat', headers=OWNER, json={'text': 'Stopp, JARVIS!', 'session': 'stop-test'})
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json()['stopped'])
        self.assertNotIn('stop-test', main.pending_actions)
        self.assertEqual(main.stop_generation, before + 1)
        later = self.client.post('/api/chat', headers=OWNER, json={'text': 'ja', 'session': 'stop-test'})
        self.assertNotEqual(later.json().get('answer', ''), 'Sehr wohl, Sir. Die Aktion wurde übergeben; ihre sichtbare Wirkung ist noch nicht überprüft.')

    def test_stop_ends_waiting_agent_job(self):
        with patch('remote_pc.last_seen', time.monotonic()):
            outcome = {}
            worker = threading.Thread(target=lambda: outcome.update(result=remote_pc.dispatch('open_app', {'app_name': 'notepad'})))
            worker.start()
            for _ in range(100):
                if remote_pc.jobs:
                    break
                time.sleep(0.01)
            self.assertEqual(self.client.post('/api/stop', headers=OWNER).json()['agent_jobs'], 1)
            worker.join(5)
        self.assertIn('Stopp', outcome['result']['error'])


class AgentSocketTests(unittest.TestCase):
    def test_agent_receives_job_and_returns_result(self):
        client = TestClient(main.app)
        code = client.post('/api/devices/pair-code', headers=OWNER, json={'name': 'Heim-PC', 'kind': 'pc_agent', 'role': 'agent'}).json()['code']
        agent = client.post('/api/devices/pair', json={'code': code}).json()
        self.addCleanup(main.db.device_remove, agent['device_id'])
        with client.websocket_connect('/ws/agent') as ws:
            ws.send_json({'type': 'auth', 'token': main.TOKEN})  # Haupt-Code ist kein Agent
            self.assertEqual(ws.receive_json()['status'], 401)
        with client.websocket_connect('/ws/agent') as ws:
            ws.send_json({'type': 'auth', 'token': agent['token']})
            self.assertEqual(ws.receive_json()['type'], 'ready')
            self.assertTrue(remote_pc.online())
            outcome = {}
            worker = threading.Thread(target=lambda: outcome.update(result=remote_pc.dispatch('device_info', {})))
            worker.start()
            job = ws.receive_json()
            self.assertEqual((job['type'], job['tool']), ('job', 'device_info'))
            ws.send_json({'type': 'result', 'id': job['id'], 'result': {'processor': 'Test-CPU'}})
            worker.join(5)
            self.assertEqual(outcome['result'], {'processor': 'Test-CPU'})
        for _ in range(100):
            if remote_pc.agent_identity() is None:
                break
            time.sleep(0.01)
        self.assertIsNone(remote_pc.agent_identity())


class AllowedFolderTests(unittest.TestCase):
    def test_only_released_folders(self):
        with tempfile.TemporaryDirectory() as allowed, tempfile.TemporaryDirectory() as other:
            Path(allowed, 'mod.py').write_text('print(1)\n', encoding='utf-8')
            Path(other, 'geheim.txt').write_text('x', encoding='utf-8')
            Path(allowed, 'zugang.env').write_text('x', encoding='utf-8')
            with patch.dict(os.environ, {'JARVIS_ALLOWED_DIRS': allowed}):
                self.assertEqual(pc_tools.read_file(str(Path(allowed, 'mod.py'))), 'print(1)\n')
                self.assertIn(str(Path(allowed).resolve()), pc_tools.list_allowed_folders()['folders'])
                with self.assertRaises(ValueError):
                    pc_tools.read_file(str(Path(other, 'geheim.txt')))
                with self.assertRaises(ValueError):
                    pc_tools.read_file(str(Path(allowed, 'zugang.env')))
                with self.assertRaises(ValueError):
                    pc_tools.read_file(str(Path(allowed, '..', Path(other).name, 'geheim.txt')))
            with self.assertRaises(ValueError):
                pc_tools.read_file(str(Path(allowed, 'mod.py')))


if __name__ == '__main__':
    unittest.main()
