import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock
from background_tasks import TaskStore
import main


class BackgroundTests(unittest.IsolatedAsyncioTestCase):
    async def test_persistence_and_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'tasks.json'
            store = TaskStore(path)
            key = store.create('Recherchiere', '10')['id']
            store.jobs[key]['next_run'] = time.time()-1
            store.save()
            restored = TaskStore(path)
            run = AsyncMock(return_value='Bericht')
            await restored.tick(run)
            run.assert_awaited_once_with('Recherchiere')
            self.assertEqual(restored.list()[0]['status'], 'completed')
            await restored.tick(run)
            self.assertEqual(run.await_count, 1)
            self.assertEqual(TaskStore(path).list()[0]['result'], 'Bericht')

    async def test_repeat_failure_and_cancel(self):
        with tempfile.TemporaryDirectory() as folder:
            store = TaskStore(Path(folder)/'tasks.json')
            key = store.create('Recherche', '10', '300')['id']
            store.jobs[key]['next_run'] = time.time()-1
            await store.tick(AsyncMock(side_effect=RuntimeError('Groq offline')))
            self.assertEqual(store.list()[0]['result'], 'Groq offline')
            self.assertEqual(store.list()[0]['status'], 'scheduled')
            self.assertGreater(store.list()[0]['next_run'], time.time())
            store.cancel(key)
            self.assertEqual(store.list(), [])

    async def test_validation_and_tool_restriction(self):
        with tempfile.TemporaryDirectory() as folder:
            store = TaskStore(Path(folder)/'tasks.json')
            with self.assertRaises(ValueError):
                store.create('Aufgabe', '10', '1')
        token = main.background_mode.set(True)
        try:
            with self.assertRaises(ValueError):
                main.execute('open_app', {'app_name':'notepad'}, 'Öffne Notepad')
            with self.assertRaises(ValueError):
                main.execute('task_create', {'prompt':'Noch eine Aufgabe'}, '')
        finally:
            main.background_mode.reset(token)
