import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from starlette.testclient import TestClient
import main
import project_tools

OWNER = {'Authorization': 'Bearer ' + main.TOKEN}


class ProjectToolTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.folder.name) / 'mod'
        (self.root / 'tests').mkdir(parents=True)
        (self.root / 'rechner.py').write_text('def plus(a, b):\n    return a + b\n', encoding='utf-8')
        (self.root / 'kaputt.py').write_text('def fehler(:\n    pass\n', encoding='utf-8')
        (self.root / 'tests' / 'test_rechner.py').write_text(
            'import os, sys, unittest\nsys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))\nimport rechner\n'
            'class T(unittest.TestCase):\n'
            '    def test_plus(self):\n        self.assertEqual(rechner.plus(2, 3), 5)\n'
            '    def test_keine_geheimnisse(self):\n        self.assertIsNone(os.environ.get("GROQ_API_KEY"))\n        self.assertIsNone(os.environ.get("JARVIS_TOKEN"))\n',
            encoding='utf-8')
        git = project_tools.git_executable()
        subprocess.run([git, 'init', '-q'], cwd=self.root, check=True)
        self.env = patch.dict(os.environ, {'JARVIS_ALLOWED_DIRS': str(self.root), 'GROQ_API_KEY': 'geheim-test', 'JARVIS_TOKEN': 'x'})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.folder.cleanup()

    def test_overview(self):
        result = project_tools.project_overview(str(self.root))
        self.assertIn('Python', result['project_type'])
        self.assertEqual(result['types']['.py'], 3)
        self.assertTrue(result['tests_found'])

    def test_find_errors(self):
        result = project_tools.project_find_errors(str(self.root))
        self.assertEqual([p['file'] for p in result['syntax_errors']], ['kaputt.py'])
        self.assertEqual(result['syntax_errors'][0]['line'], 1)

    def test_search(self):
        hits = project_tools.search_code(str(self.root), 'return a + b')['hits']
        self.assertEqual(hits[0]['file'], 'rechner.py')

    def test_outside_allowed_folder_is_blocked(self):
        with self.assertRaises(ValueError):
            project_tools.project_overview(str(Path(self.folder.name)))

    def test_git_status_diff_commit(self):
        self.assertIn('rechner.py', project_tools.git_status(str(self.root))['status'])
        self.assertEqual(project_tools.git_commit(str(self.root), 'Erster Stand')['status'], 'committed')
        (self.root / 'rechner.py').write_text('def plus(a, b):\n    return b + a\n', encoding='utf-8')
        self.assertIn('return b + a', project_tools.git_diff(str(self.root))['diff'])
        self.assertIn('Erster Stand', project_tools.git_log(str(self.root))['log'])

    def test_run_tests_without_secrets(self):
        (self.root / 'kaputt.py').unlink()
        result = project_tools.run_tests(str(self.root))
        self.assertTrue(result['passed'], result['output_tail'])

    def test_commit_and_tests_need_confirmation(self):
        for tool, args in (('run_tests', {'path': str(self.root)}), ('git_commit', {'path': str(self.root), 'message': 'Test'})):
            with self.assertRaises(main.ConfirmationRequired):
                main.execute(tool, args, 'bitte')

    def test_confirmation_question_in_chat(self):
        main.rate.clear()
        call = [{'id': 'c1', 'type': 'function', 'function': {'name': 'run_tests', 'arguments': '{"path": "' + str(self.root).replace('\\', '\\\\') + '"}'}}]
        reply = main.httpx.Response(200, json={'choices': [{'message': {'role': 'assistant', 'content': None, 'tool_calls': call}}]})
        from unittest.mock import AsyncMock
        with patch('ai_provider.CHOICE', Path(main.tempfile.gettempdir()) / 'jarvis-test-missing-choice.json'), \
             patch.dict(os.environ, {'JARVIS_AI_PROVIDER': 'groq'}), \
             patch('main.httpx.AsyncClient.post', new=AsyncMock(return_value=reply)):
            result = TestClient(main.app).post('/api/chat', headers=OWNER, json={'text': 'Teste mein Projekt', 'session': 'm6-test'}).json()
        self.assertTrue(result['confirmation_required'])
        self.assertIn('Tests', result['answer'])
        main.pending_actions.pop('m6-test', None)
        main.forget_session('m6-test')

    def test_long_tools_get_more_time(self):
        self.assertGreaterEqual(main.remote_pc.TOOL_TIMEOUTS['run_tests'], 300)


if __name__ == '__main__':
    unittest.main()
