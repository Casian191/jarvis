"""Selbsttest auf dem Server: Groq erreichbar? PC-Agent online? Optional ein echter Auftrag.

    .venv/bin/python tools/selftest.py [--task "Erstelle auf dem Desktop einen Ordner Test"]
Gibt keine Geheimnisse aus (weder Groq-Key noch Zugangscode).
"""
import argparse
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    values = {}
    for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.strip().startswith('#'):
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--task')
    args = parser.parse_args()
    env = load_env()
    base = 'http://127.0.0.1:' + env.get('JARVIS_PORT', '8000')
    headers = {'Authorization': 'Bearer ' + env.get('JARVIS_TOKEN', '')}
    key = env.get('GROQ_API_KEY', '')
    groq = httpx.get('https://api.groq.com/openai/v1/models', headers={'Authorization': 'Bearer ' + key}, timeout=15) if key else None
    print('Groq-Key eingetragen:', bool(key), '| Groq antwortet:', groq.status_code if groq else '-')
    status = httpx.get(base + '/api/status', headers=headers, timeout=20)
    print('JARVIS-Server:', status.status_code)
    if status.status_code == 200:
        pc = next((d for d in status.json()['devices'] if d['id'] == 'pc'), {})
        print('PC-Agent:', pc.get('status'), '| Quelle:', pc.get('source', '-'))
    if args.task:
        print('Auftrag:', args.task)
        answer = httpx.post(base + '/api/chat', headers=headers, timeout=180,
                            json={'text': args.task, 'session': 'selftest', 'input_device': 'pc'})
        data = answer.json()
        print('Antwort (HTTP', str(answer.status_code) + '):', data.get('answer') or data.get('detail'))
        print('Emotion:', data.get('emotion'))
        for action in data.get('actions', []):
            print('Aktion:', action['tool'], '→', json.dumps(action['result'], ensure_ascii=False)[:300])


if __name__ == '__main__':
    sys.exit(main())
