import os
import unittest
from unittest.mock import patch, MagicMock
import mail_tools


class MailTests(unittest.TestCase):
    def test_missing_credentials_are_explicit(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(mail_tools.check_email()['connected'])

    def test_readonly_and_peek(self):
        client = MagicMock()
        client.select.return_value = ('OK', [])
        raw = b'From: sender@example.com\r\nSubject: Test\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nHello'
        client.uid.side_effect = [('OK',[b'1']), ('OK',[(b'header',raw)])]
        factory = MagicMock()
        factory.return_value.__enter__.return_value = client
        with patch.dict(os.environ, {'JARVIS_MAIL_HOST':'imap.example.com','JARVIS_MAIL_ACCOUNT':'test','JARVIS_MAIL_APP_PASSWORD':'secret'}),patch('mail_tools.imaplib.IMAP4_SSL',factory):
            result = mail_tools.check_email()
        self.assertEqual(result['messages'][0]['subject'],'Test')
        client.select.assert_called_once_with('INBOX',readonly=True)
        self.assertIn('BODY.PEEK',client.uid.call_args.args[2])

    def test_limit(self):
        with self.assertRaises(ValueError):
            mail_tools.check_email('100')

    def test_gmail_requires_app_password_before_network(self):
        with patch.dict(os.environ, {'JARVIS_MAIL_HOST':'imap.gmail.com','JARVIS_MAIL_ACCOUNT':'test','JARVIS_MAIL_APP_PASSWORD':'short'}),patch('mail_tools.imaplib.IMAP4_SSL') as connect:
            with self.assertRaisesRegex(ValueError,'16-stelliges'):
                mail_tools.check_email()
            connect.assert_not_called()
