import unittest
from unittest.mock import patch, MagicMock
import os
import httpx
from starlette.testclient import TestClient
import main
import screen_vision


class ScreenTests(unittest.TestCase):
    def test_requires_consent_before_screenshot(self):
        with patch('screen_vision.desktop_tools.gui') as gui:
            with self.assertRaises(main.ConfirmationRequired):
                main.execute('analyze_screen',{},'Was siehst du?')
            gui.assert_not_called()

    def test_analysis_uses_mock_image_not_real_desktop(self):
        response=httpx.Response(200,json={'choices':[{'message':{'content':'Ein blaues Testbild.'}}]})
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test'}),patch('screen_vision.windows_capture.capture',return_value=(b'test-png',(100,100))),patch('screen_vision.httpx.post',return_value=response) as post:
            result=screen_vision.analyze_screen()
            self.assertEqual(result['analysis'],'Ein blaues Testbild.')
            url=post.call_args.kwargs['json']['messages'][1]['content'][1]['image_url']['url']
            self.assertTrue(url.startswith('data:image/png;base64,'))

    def test_confirmed_analysis_is_spoken(self):
        main.rate.clear()
        main.pending_actions['screen-test']={'tool':'analyze_screen','args':{},'user':'Schau auf den Bildschirm','created':main.time.monotonic()}
        with patch.dict(main.TOOLS['analyze_screen'],{'handler':lambda:{'analysis':'Testbeschreibung'}}):
            response=TestClient(main.app).post('/api/chat',headers={'Authorization':'Bearer '+main.TOKEN},json={'text':'ja','session':'screen-test'})
            self.assertIn('Testbeschreibung',response.json()['answer'])
            self.assertIn('Sir',response.json()['answer'])
        main.sessions.pop('screen-test',None)
