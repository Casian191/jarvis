import os
import unittest
from unittest.mock import patch
from starlette.testclient import TestClient
import main
import telemetry


class TelemetryTests(unittest.TestCase):
    def test_android_without_psutil(self):
        with patch('telemetry.psutil',None),patch('telemetry.Path.read_text',side_effect=PermissionError):
            data=telemetry.snapshot()
            self.assertEqual(data['status'],'online')
            self.assertIsNone(data['cpu_percent'])
            self.assertIsNone(data['ram_percent'])
            self.assertGreaterEqual(data['disk_percent'],0)

    def test_real_host_fields(self):
        data = telemetry.snapshot()
        self.assertGreater(data['ram_total_bytes'],0)
        self.assertGreaterEqual(data['cpu_percent'],0)
        self.assertEqual(data['source'],'server_host')

    def test_report_auth_and_validation(self):
        client=TestClient(main.app)
        payload={'device_id':'iphone','battery_percent':42}
        self.assertEqual(client.post('/api/telemetry/report',json=payload).status_code,401)
        with patch.dict(os.environ,{'JARVIS_IPHONE_REPORT_TOKEN':'test-device'}):
            response=client.post('/api/telemetry/report',json=payload,headers={'Authorization':'Bearer test-device'})
            self.assertEqual(response.status_code,200)
            self.assertEqual(telemetry.all_devices()['iphone']['battery_percent'],42)
            payload['battery_percent']=999
            self.assertEqual(client.post('/api/telemetry/report',json=payload,headers={'Authorization':'Bearer test-device'}).status_code,422)
        with telemetry.lock:
            telemetry.reports.pop('iphone',None)

    def test_stale_reports(self):
        with patch.dict(telemetry.reports,{'iphone':{'updated':0,'battery_percent':99}},clear=True):
            self.assertEqual(telemetry.all_devices()['iphone']['status'],'offline')

