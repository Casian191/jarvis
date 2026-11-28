import unittest
from starlette.testclient import TestClient
import main
import sleep_mode


class SleepTests(unittest.TestCase):
    def test_sleep_prevents_actions_and_wake_resumes(self):
        main.rate.clear()
        client=TestClient(main.app)
        headers={'Authorization':'Bearer '+main.TOKEN}
        def send(text):
            return client.post('/api/chat',headers=headers,json={'text':text,'session':'sleep-test'}).json()
        try:
            self.assertTrue(send('Jarvis, geh schlafen.')['sleeping'])
            result=send('Öffne Chrome')
            self.assertEqual(result['answer'],'')
            self.assertEqual(result['actions'],[])
            self.assertFalse(send('Aufwachen, Jarvis!')['sleeping'])
            self.assertNotIn('sleep-test',main.sleeping_sessions)
        finally:
            main.sleeping_sessions.discard('sleep-test')

    def test_exact_commands_only(self):
        self.assertIsNone(sleep_mode.command('Erkläre mir warum Menschen schlafen gehen'))
        self.assertEqual(sleep_mode.command('Aufwachen, JARVIS!'),'wake')
        self.assertEqual(sleep_mode.command('Hey JARVIS'),'wake')
        self.assertEqual(sleep_mode.command('JARVIS, schlafen.'),'sleep')
        self.assertEqual(sleep_mode.command('JARVIS, Ruhemodus!'),'sleep')
        self.assertIsNone(sleep_mode.command('Was ist ein Ruhemodus beim PC?'))
