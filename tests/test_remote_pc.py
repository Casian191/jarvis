import asyncio
import os
import time
import unittest
from unittest.mock import patch
from starlette.testclient import TestClient
import main
import remote_pc
import laptop_agent


class RemoteTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatch_and_result(self):
        with patch('remote_pc.last_seen',time.monotonic()):
            task=asyncio.create_task(asyncio.to_thread(remote_pc.dispatch,'open_app',{'app_name':'notepad'}))
            job=None
            for _ in range(50):
                await asyncio.sleep(0.01)
                job=remote_pc.poll()
                if job:break
            self.assertIsNotNone(job)
            self.assertEqual(job['tool'],'open_app')
            self.assertTrue(remote_pc.finish(job['id'],{'status':'started'}))
            self.assertEqual(await task,{'status':'started'})
            self.assertFalse(remote_pc.finish(job['id'],{}))

    async def test_offline_fails(self):
        with patch('remote_pc.last_seen',0):
            with self.assertRaises(ValueError):
                remote_pc.dispatch('open_app',{'app_name':'notepad'})

    async def test_unknown_agent_tool_rejected(self):
        with self.assertRaises(ValueError):
            laptop_agent.local_action({'tool':'shell','args':{'command':'bad'}})

    async def test_endpoint_authentication(self):
        client=TestClient(main.app)
        self.assertEqual(client.get('/api/laptop/poll').status_code,401)
        with patch.dict(os.environ,{'JARVIS_LAPTOP_TOKEN':'test-device'}):
            self.assertEqual(client.get('/api/laptop/poll',headers={'Authorization':'Bearer test-device'}).status_code,200)
