import unittest
from unittest.mock import patch
from starlette.testclient import TestClient
import httpx
import main


class QuestTests(unittest.TestCase):
    def test_quest_input_output_accepted(self):
        main.rate.clear()
        # No external API: test validation without triggering any device action.
        # Unabhängig von data/ai_choice.json und der echten .env testen.
        with patch('ai_provider.CHOICE', main.Path(main.tempfile.gettempdir())/'jarvis-test-missing-choice.json'), \
             patch.dict(main.os.environ, {'JARVIS_AI_PROVIDER':'openai','OPENAI_API_KEY':''}):
            result=TestClient(main.app).post('/api/chat',headers={'Authorization':'Bearer '+main.TOKEN},json={'text':'Hallo','input_device':'quest','output_device':'quest','execution_device':'pc'})
        self.assertEqual(result.status_code,503)
        self.assertIn('OPENAI_API_KEY',result.json()['detail'])
