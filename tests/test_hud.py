import re
import unittest
from starlette.testclient import TestClient
import main


class HudTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_start_page_is_hud_and_dashboard_moved(self):
        start = self.client.get('/')
        self.assertEqual(start.status_code, 200)
        self.assertIn('id="orb"', start.text)
        self.assertIn('/hud.js', start.text)
        dashboard = self.client.get('/dashboard')
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn('id="pairSection"', dashboard.text)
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


if __name__ == '__main__':
    unittest.main()
