import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from starlette.testclient import TestClient
import main
import ai_provider
import telemetry


class SettingsTests(unittest.TestCase):
    def test_provider_change_persistent_and_secret_free(self):
        with tempfile.TemporaryDirectory() as folder,patch('ai_provider.CHOICE',Path(folder)/'choice.json'),patch.dict(os.environ,{'GROQ_API_KEY':'private-test','OPENAI_API_KEY':'other-private'}):
            client=TestClient(main.app)
            self.assertEqual(client.post('/api/ai-settings',json={'provider':'groq'}).status_code,401)
            result=client.post('/api/ai-settings',headers={'Authorization':'Bearer '+main.TOKEN},json={'provider':'groq'})
            self.assertEqual(result.status_code,200)
            self.assertEqual(ai_provider.settings()['provider'],'groq')
            self.assertNotIn('private-test',result.text)
            self.assertNotIn('private-test',ai_provider.CHOICE.read_text())

    def test_missing_key_rejected(self):
        with tempfile.TemporaryDirectory() as folder,patch('ai_provider.CHOICE',Path(folder)/'choice.json'),patch.dict(os.environ,{'GROQ_API_KEY':''}):
            with self.assertRaises(ValueError):ai_provider.select('groq')

    def test_real_system_info_fields(self):
        data=telemetry.snapshot()
        for key in ('processor','physical_cores','threads','gpu_names','disk_total_bytes','ram_total_bytes','temperature_sensors'):
            self.assertIn(key,data)
        self.assertEqual(telemetry.device_info('server')['device_id'],'server')
