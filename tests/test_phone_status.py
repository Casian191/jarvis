import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import phone_status


class PhoneStatusTests(unittest.TestCase):
    def test_heartbeat_and_stale(self):
        with tempfile.TemporaryDirectory() as folder,patch('phone_status.PATH',Path(folder)/'status.json'):
            self.assertFalse(phone_status.read()['online'])
            phone_status.write('listening')
            self.assertTrue(phone_status.read()['online'])
            with patch('phone_status.time.time',return_value=999999999999):
                self.assertFalse(phone_status.read()['online'])
            phone_status.write('offline')
            self.assertFalse(phone_status.read()['online'])
