import os
import unittest
from unittest.mock import patch, MagicMock
import wake_pc


class WakeTests(unittest.TestCase):
    def test_magic_packet(self):
        sock=MagicMock()
        with patch.dict(os.environ,{'JARVIS_PC_MAC':'00-11-22-33-44-55','JARVIS_WOL_BROADCAST':'255.255.255.255'}),patch('wake_pc.socket.socket') as socket:
            socket.return_value.__enter__.return_value=sock
            self.assertEqual(wake_pc.wake_pc()['status'],'wake_packet_sent')
            packet,target=sock.sendto.call_args.args
            self.assertEqual(len(packet),102)
            self.assertEqual(packet[:6],b'\xff'*6)
            self.assertEqual(target,('255.255.255.255',9))

    def test_invalid_mac(self):
        with patch.dict(os.environ,{'JARVIS_PC_MAC':''}):
            with self.assertRaises(ValueError):
                wake_pc.wake_pc()
