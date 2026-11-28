import re
import unittest
from starlette.testclient import TestClient
import main


class HudTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_dashboard_is_main_and_hud_reachable(self):
        start = self.client.get('/')
        self.assertEqual(start.status_code, 200)
        self.assertIn('id="pairSection"', start.text)
        hud = self.client.get('/hud')
        self.assertEqual(hud.status_code, 200)
        self.assertIn('id="orb"', hud.text)
        self.assertIn('/hud.js', hud.text)
        self.assertIn('href="/hud"', start.text)
        self.assertEqual(self.client.get('/hud.js').status_code, 200)

    def test_every_hud_control_exists(self):
        html = (main.ROOT / 'hud.html').read_text(encoding='utf-8')
        script = (main.ROOT / 'hud.js').read_text(encoding='utf-8')
        ids = set(re.findall(r'id="([^"]+)"', html))
        self.assertEqual(len(ids), len(re.findall(r'id="([^"]+)"', html)), 'doppelte IDs')
        missing = set(re.findall(r"\$\('([^']+)'\)", script)) - ids
        self.assertFalse(missing, missing)

    def test_no_simulated_values(self):
        script = (main.ROOT / 'hud.js').read_text(encoding='utf-8')
        self.assertNotIn('Math.random', script)
        self.assertNotIn("'simuliert'", script)
        self.assertNotIn('drift(', script)

    def test_hud_keeps_template_design(self):
        html = (main.ROOT / 'hud.html').read_text(encoding='utf-8')
        for part in ('SYSTEMTELEMETRIE', 'PROZESSORLAST', 'id="graph"', 'id="cmd"', '--b:#3b9bff'):
            self.assertIn(part, html)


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
