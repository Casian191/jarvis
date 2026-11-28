import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from starlette.testclient import TestClient
import main
from background_tasks import TaskStore


class DashboardTests(unittest.IsolatedAsyncioTestCase):
    async def test_callback_schedule_ring_and_dismiss(self):
        with tempfile.TemporaryDirectory() as folder,patch('main.calls',TaskStore(Path(folder)/'calls.json')):
            client=TestClient(main.app)
            headers={'Authorization':'Bearer '+main.TOKEN}
            self.assertEqual(client.post('/api/calls/schedule',json={'delay_seconds':10}).status_code,401)
            result=client.post('/api/calls/schedule',headers=headers,json={'delay_seconds':10})
            self.assertEqual(result.status_code,200)
            key=result.json()['id']
            self.assertEqual(client.get('/api/calls',headers=headers).json(),[])
            main.calls.jobs[key]['next_run']=0
            await main.calls.tick(main.prepare_call)
            incoming=client.get('/api/calls',headers=headers).json()
            self.assertEqual(incoming[0]['id'],key)
            self.assertEqual(client.post('/api/calls/dismiss',headers=headers,json={'task_id':key}).status_code,200)
            self.assertEqual(client.get('/api/calls/all',headers=headers).json(),[])

    async def test_every_script_control_exists(self):
        html=(main.ROOT/'index.html').read_text(encoding='utf-8')
        ids=set(re.findall(r'id="([^"]+)"',html))
        self.assertEqual(len(ids),len(re.findall(r'id="([^"]+)"',html)))
        script_names=re.findall(r'<script src="/([^"]+)"',html)
        scripts=html+'\n'+''.join((main.ROOT/name).read_text(encoding='utf-8') for name in script_names)
        referenced=set(re.findall(r"\$\('([^']+)'\)",scripts))
        self.assertFalse(referenced-ids,referenced-ids)
        self.assertNotIn('id="cmd"',html)
