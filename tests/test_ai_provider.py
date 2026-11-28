import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch,AsyncMock
from starlette.testclient import TestClient
import ai_provider
import main


class ProviderTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        selection=patch('ai_provider.CHOICE',Path(folder.name)/'choice.json')
        selection.start();self.addCleanup(selection.stop)

    def test_credit_exhaustion_is_not_reported_as_invalid_key(self):
        response=main.httpx.Response(429,json={'error':{'code':'credit_balance_exhausted','type':'insufficient_quota'}})
        text=ai_provider.error_message(response,'OpenAI','Spracherkennung')
        self.assertIn('Guthaben',text)
        self.assertNotIn('abgelehnt',text)

    def test_reasoning_model_compatible_parameters(self):
        with patch.dict(os.environ,{'JARVIS_AI_PROVIDER':'openai','OPENAI_MODEL':'gpt-5.4'}):
            payload=ai_provider.chat_payload([],[])
            self.assertIn('max_completion_tokens',payload)
            self.assertNotIn('max_tokens',payload)
            self.assertNotIn('temperature',payload)
            self.assertEqual(payload['reasoning_effort'],'medium')

    def test_openai_configuration(self):
        with patch.dict(os.environ,{'JARVIS_AI_PROVIDER':'openai','OPENAI_API_KEY':'test'}):
            value=ai_provider.settings()
            self.assertEqual(value['base'],'https://api.openai.com/v1')
            self.assertEqual(value['key_var'],'OPENAI_API_KEY')

    def test_groq_is_default(self):
        environment={k:v for k,v in os.environ.items() if k!='JARVIS_AI_PROVIDER'}
        with patch.dict(os.environ,environment,clear=True):
            self.assertEqual(ai_provider.current_provider(),'groq')

    def test_groq_still_selectable(self):
        with patch.dict(os.environ,{'JARVIS_AI_PROVIDER':'groq','GROQ_API_KEY':'test'}):
            self.assertEqual(ai_provider.settings()['transcribe'],'whisper-large-v3-turbo')

    def test_openai_chat_endpoint(self):
        main.rate.clear()
        result=main.httpx.Response(200,json={'choices':[{'message':{'role':'assistant','content':'Hallo, Sir.'}}]})
        with patch.dict(os.environ,{'JARVIS_AI_PROVIDER':'openai','OPENAI_API_KEY':'test','JARVIS_OPENAI_AGENT':'false'}),patch('main.httpx.AsyncClient.post',new=AsyncMock(return_value=result)) as post:
            response=TestClient(main.app).post('/api/chat',headers={'Authorization':'Bearer '+main.TOKEN},json={'text':'Hallo','session':'provider-test'})
            self.assertEqual(response.status_code,200)
            self.assertEqual(post.call_args.args[0],'https://api.openai.com/v1/chat/completions')
            self.assertEqual(post.call_args.kwargs['json']['model'],'gpt-5.4')
        main.sessions.pop('provider-test',None)

    def test_groq_token_limit_distinguished(self):
        response=main.httpx.Response(429,headers={'retry-after':'12'},json={'error':{'message':'Rate limit reached for tokens per minute (TPM)'}})
        text=ai_provider.error_message(response,'Groq','KI-Anfrage')
        self.assertIn('Tokenlimit pro Minute',text)
        self.assertIn('12 Sekunden',text)

    def test_audio_and_chat_counters_are_separate(self):
        main.rate.clear()
        main.rate.extend([main.time.monotonic()]*60)
        main.speech_rate.clear()
        response=TestClient(main.app).post('/api/transcribe',headers={'Authorization':'Bearer '+main.TOKEN,'Content-Type':'text/plain'},content=b'invalid')
        self.assertEqual(response.status_code,415)
        main.rate.clear()
        main.speech_rate.clear()
