import json
import re
import unittest
from starlette.testclient import TestClient
import main

IOS = main.ROOT / 'ios'


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_manifest_and_icons_are_served(self):
        manifest = self.client.get('/manifest.webmanifest')
        self.assertEqual(manifest.status_code, 200)
        data = json.loads(manifest.content)
        self.assertEqual(data['display'], 'standalone')
        for icon in data['icons']:
            response = self.client.get(icon['src'])
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.content.startswith(b'\x89PNG'))
        self.assertEqual(self.client.get('/icons/icon-180.png').status_code, 200)
        self.assertEqual(self.client.get('/icons/..%2F.env').status_code, 404)
        self.assertEqual(self.client.get('/icons/geheim.png').status_code, 404)

    def test_service_worker_never_caches(self):
        script = self.client.get('/sw.js')
        self.assertEqual(script.status_code, 200)
        self.assertNotIn('caches.open', script.text)

    def test_index_links_manifest(self):
        html = (main.ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertIn('rel="manifest"', html)
        self.assertIn('apple-touch-icon', html)


class IOSProjectTests(unittest.TestCase):
    def test_project_files_exist(self):
        for name in ('project.yml', 'JARVIS/JARVISApp.swift', 'JARVIS/ContentView.swift', 'JARVIS/JarvisWebView.swift',
                     'JARVIS/Shortcuts.swift', 'JARVIS/Assets.xcassets/AppIcon.appiconset/icon-1024.png'):
            self.assertTrue((IOS / name).exists(), name)
        self.assertTrue((main.ROOT / '.github' / 'workflows' / 'ios.yml').exists())

    def test_microphone_text_and_https_only(self):
        project = (IOS / 'project.yml').read_text(encoding='utf-8')
        self.assertIn('NSMicrophoneUsageDescription', project)
        self.assertNotIn('NSAllowsArbitraryLoads', project)
        web = (IOS / 'JARVIS' / 'JarvisWebView.swift').read_text(encoding='utf-8')
        self.assertIn('type == .microphone', web)
        self.assertIn('isOwnServer', web)

    def test_icon_catalog(self):
        contents = json.loads((IOS / 'JARVIS' / 'Assets.xcassets' / 'AppIcon.appiconset' / 'Contents.json').read_text(encoding='utf-8'))
        self.assertEqual(contents['images'][0]['size'], '1024x1024')

    def test_swift_braces_balanced(self):
        for path in (IOS / 'JARVIS').glob('*.swift'):
            text = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"', '""', path.read_text(encoding='utf-8'))
            self.assertEqual(text.count('{'), text.count('}'), path.name)
            self.assertEqual(text.count('('), text.count(')'), path.name)


if __name__ == '__main__':
    unittest.main()
