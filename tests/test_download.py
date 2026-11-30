import re
import unittest
from starlette.testclient import TestClient
import main


class DownloadTests(unittest.TestCase):
    def test_download_page_without_and_with_ipa(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        client = TestClient(main.app)
        with tempfile.TemporaryDirectory() as folder, patch('main.DOWNLOADS', Path(folder)):
            page = client.get('/download', headers={'host': '194.15.36.70'})
            self.assertEqual(page.status_code, 200)
            self.assertIn('noch nicht', page.text)
            self.assertIn('jarvis.194-15-36-70.sslip.io', page.text)
            self.assertEqual(client.get('/download/JARVIS.ipa').status_code, 404)
            (Path(folder) / 'JARVIS-unsigned.ipa').write_bytes(b'PK-test')
            page = client.get('/download')
            self.assertIn('herunterladen', page.text)
            ipa = client.get('/download/JARVIS.ipa')
            self.assertEqual(ipa.content, b'PK-test')
            self.assertIn('JARVIS.ipa', ipa.headers['content-disposition'])

    def test_host_header_is_sanitized(self):
        page = TestClient(main.app).get('/download', headers={'host': 'evil"><script>x</script>'})
        self.assertNotIn('<script>x', page.text)


if __name__ == '__main__':
    unittest.main()
