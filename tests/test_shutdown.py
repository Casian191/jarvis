import unittest
from unittest.mock import patch, MagicMock
import desktop_tools
import main


class ShutdownTests(unittest.TestCase):
    def test_shutdown_requires_confirmation(self):
        with self.assertRaises(main.ConfirmationRequired):
            main.execute('shutdown_pc',{},'Fahre den PC herunter')

    def test_shutdown_has_delay_and_no_force(self):
        with patch('desktop_tools.os.name','nt'),patch('desktop_tools.subprocess.run',return_value=MagicMock(returncode=0)) as run:
            self.assertEqual(desktop_tools.shutdown_pc()['status'],'shutdown_scheduled')
            self.assertEqual(run.call_args.args[0][1:],['/s','/t','60'])
            self.assertNotIn('/f',run.call_args.args[0])
