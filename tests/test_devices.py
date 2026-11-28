import os
import unittest
from unittest.mock import patch
import devices


class DeviceTests(unittest.TestCase):
    def test_offline(self):
        with patch.dict(os.environ, {'FIRE_TV_SERIAL': '192.168.1.5:5555'}), patch('devices.adb', side_effect=ValueError('offline')):
            tv = devices.list_devices()[1]
            self.assertEqual(tv['status'], 'offline')
            self.assertEqual(tv['capabilities'], [])

    def test_key_validation(self):
        with patch('devices.tv_command') as run:
            with self.assertRaises(ValueError):
                devices.tv_remote_key('home; rm -rf /')
            run.assert_not_called()
            devices.tv_remote_key('home')
            run.assert_called_once_with('input', 'keyevent', '3')

    def test_package_validation(self):
        with patch('devices.tv_list_apps', return_value=['com.app']), patch('devices.tv_command') as run:
            with self.assertRaises(ValueError):
                devices.tv_open_app('com.app;bad')
            run.assert_not_called()

    def test_shortcut_manual_only(self):
        with patch.dict(os.environ, {'IPHONE_SHORTCUTS': 'YouTube öffnen'}):
            result = devices.iphone_shortcut_link('YouTube öffnen', 'a&b')
            self.assertEqual(result['status'], 'manual_action_required')
            self.assertIn('a%26b', result['url'])
            with self.assertRaises(ValueError):
                devices.iphone_shortcut_link('Unbekannt')

    def test_serial_validation(self):
        with patch.dict(os.environ, {'FIRE_TV_SERIAL': '-bad;command'}):
            with self.assertRaises(ValueError):
                devices.serial()
