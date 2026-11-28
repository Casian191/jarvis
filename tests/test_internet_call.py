import os
import unittest
from unittest.mock import patch
import internet_call


class InternetCallTests(unittest.TestCase):
    def test_only_configured_linphone_address(self):
        with patch('internet_call.os.name','nt'):
            for target in ('','tel:+43123','sip:user@other.example','sip:user@sip.linphone.org;bad'):
                with patch.dict(os.environ,{'JARVIS_SIP_TARGET':target}):
                    with self.assertRaises(ValueError):internet_call.call_owner()
