"""Leichter JSON-Scheduler: kein lokales Modell, keine Datenbank."""
import asyncio
import json
import os
import tempfile
import threading
import time
import uuid
from pathlib import Path


class TaskStore:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.jobs = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else {}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, filename = tempfile.mkstemp(dir=self.path.parent, suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as file:
                json.dump(self.jobs, file, ensure_ascii=False, indent=2)
            os.replace(filename, self.path)
        finally:
            if os.path.exists(filename):
                os.unlink(filename)

    def create(self, prompt, delay_seconds='60', interval_seconds='0'):
        try:
            delay, interval = int(delay_seconds), int(interval_seconds)
        except ValueError:
            raise ValueError('Zeitangaben müssen ganze Sekunden sein.')
        if not 10 <= delay <= 31536000 or (interval != 0 and not 300 <= interval <= 31536000):
            raise ValueError('Start frühestens in 10 Sekunden; Wiederholung mindestens alle 5 Minuten.')
        if not prompt.strip() or len(prompt) > 4000:
            raise ValueError('Aufgabe muss 1 bis 4000 Zeichen haben.')
        with self.lock:
            if len(self.jobs) >= 50:
                raise ValueError('Maximal 50 Aufgaben. Alte Aufgaben zuerst entfernen.')
            key = uuid.uuid4().hex[:12]
            self.jobs[key] = {'id': key, 'prompt': prompt, 'next_run': time.time()+delay,
                              'interval': interval, 'status': 'scheduled', 'result': '', 'updated': time.time()}
            self.save()
        return {'id': key, 'scheduled': True, 'note': 'Server muss laufen. Hintergrundtools sind auf Recherche, Wetter und Lesen begrenzt.'}

    def list(self):
        with self.lock:
            return [dict(job) for job in self.jobs.values()]

    def cancel(self, task_id):
        with self.lock:
            if task_id not in self.jobs:
                raise ValueError('Aufgabe nicht gefunden.')
            del self.jobs[task_id]
            self.save()
        return {'cancelled': task_id}

    def recover(self):
        with self.lock:
            for job in self.jobs.values():
                if job['status'] == 'running':
                    job['status'] = 'scheduled'
            self.save()

    async def tick(self, run):
        now = time.time()
        with self.lock:
            due = next((dict(j) for j in self.jobs.values() if j['status']=='scheduled' and j['next_run']<=now), None)
            if not due:
                return
            self.jobs[due['id']]['status'] = 'running'
            self.save()
        try:
            result = await asyncio.wait_for(run(due['prompt']), 180)
            state = 'completed'
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            result, state = (str(exc)[:500] if isinstance(exc, RuntimeError) else 'Aufgabe fehlgeschlagen. Groq-Key, Verbindung und Limits prüfen.'), 'failed'
        with self.lock:
            job = self.jobs.get(due['id'])
            if job is None:
                return
            job.update(result=str(result)[:8000], status=state, updated=time.time())
            if job['interval']:
                job.update(next_run=time.time()+job['interval'], status='scheduled')
            self.save()

    async def loop(self, run):
        self.recover()
        while True:
            await self.tick(run)
            await asyncio.sleep(5)
