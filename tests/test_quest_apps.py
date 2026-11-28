import unittest
from unittest.mock import patch
import devices


class QuestAppTests(unittest.TestCase):
    def test_unknown_package_not_launched(self):
        with patch('devices.quest_list_apps',return_value=['com.example.game']),patch('devices.quest_command') as call:
            with self.assertRaises(ValueError):
                devices.quest_open_app('bad;command')
            call.assert_not_called()

    def test_launcher_success(self):
        with patch('devices.quest_list_apps',return_value=['com.example.game']),patch('devices.quest_command',side_effect=['com.example.game/.MainActivity\n','Status: ok\n']) as call:
            self.assertEqual(devices.quest_open_app('com.example.game')['device'],'quest')
            self.assertEqual(call.call_args.args,('am','start','-W','-n','com.example.game/.MainActivity'))

    def test_failed_start_not_claimed_success(self):
        with patch('devices.quest_list_apps',return_value=['com.example.game']),patch('devices.quest_command',side_effect=['com.example.game/.MainActivity\n','Error: denied']):
            with self.assertRaises(ValueError):
                devices.quest_open_app('com.example.game')
