"""Legt auf dem Server direkt ein Gerät an (ohne Kopplungscode) und gibt die Agent-Konfiguration als JSON aus.

Auf dem Server (als Benutzer jarvis):
    .venv/bin/python tools/add_device.py --name Heim-PC --kind pc_agent --server https://jarvis.example
Die Ausgabe ist der Inhalt für data/agent.json (bzw. voice.json / phone.json) auf dem Gerät.
"""
import argparse
import json
import os
import secrets
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load_env():
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.strip().startswith('#'):
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--name', required=True)
    parser.add_argument('--kind', default='pc_agent')
    parser.add_argument('--server', required=True)
    args = parser.parse_args()
    import access
    if args.kind not in access.KINDS:
        raise SystemExit('Unbekannter Gerätetyp.')
    role = 'agent' if args.kind == 'pc_agent' else 'device'
    load_env()
    from database import Database
    db = Database()
    token = secrets.token_urlsafe(32)
    device_id = uuid.uuid4().hex[:16]
    db.device_add(device_id, args.name[:60], args.kind, role, access.token_hash(token))
    db.log_action('cli', 'server', 'device_paired', {'name': args.name, 'role': role}, {'device_id': device_id})
    print(json.dumps({'server': args.server.rstrip('/'), 'token': token, 'device_id': device_id}))


if __name__ == '__main__':
    main()
