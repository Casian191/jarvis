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
    parser.add_argument('--voice', action='store_true', help='Stimme und Spracherkennung prüfen')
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
    if args.voice:
        speech = httpx.post(base + '/api/speak', headers=headers, json={'text': 'Systeme bereit, Sir.'}, timeout=60)
        print('Stimme (/api/speak):', speech.status_code, speech.headers.get('content-type'), len(speech.content), 'Bytes',
              '' if speech.status_code == 200 else speech.json().get('detail'))
        import io, math, struct, wave
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000)
            wav.writeframes(b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * 440 * i / 16000))) for i in range(16000)))
        heard = httpx.post(base + '/api/transcribe', headers={**headers, 'Content-Type': 'audio/wav'}, content=buffer.getvalue(), timeout=60)
        print('Spracherkennung (/api/transcribe):', heard.status_code, heard.json())
        if heard.status_code != 200 and key:
            direct = httpx.post('https://api.groq.com/openai/v1/audio/transcriptions', headers={'Authorization': 'Bearer ' + key},
                                files={'file': ('test.wav', buffer.getvalue(), 'audio/wav')},
                                data={'model': 'whisper-large-v3-turbo', 'language': 'de'}, timeout=60)
            try:
                error = direct.json().get('error', {})
            except ValueError:
                error = {'message': direct.text[:300]}
            print('Groq direkt:', direct.status_code, '| Code:', error.get('code'), '| Typ:', error.get('type'), '| Meldung:', error.get('message'))
            models = httpx.get('https://api.groq.com/openai/v1/models', headers={'Authorization': 'Bearer ' + key}, timeout=15).json().get('data', [])
            print('Sprachmodelle für diesen Key:', [m['id'] for m in models if 'whisper' in m['id']] or 'keine')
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
