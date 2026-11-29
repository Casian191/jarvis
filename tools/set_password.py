"""Sirs Anmelde-Passwort festlegen (auf dem Server, verdeckte Eingabe).

    sudo -u jarvis /opt/jarvis/.venv/bin/python /opt/jarvis/tools/set_password.py
Gespeichert wird nur ein scrypt-Hash in der Datenbank – das Passwort selbst nirgends.
"""
import getpass
import os
import sys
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
    import access
    load_env()
    from database import Database
    print(f'Neues JARVIS-Passwort festlegen (mindestens {access.MIN_PASSWORD} Zeichen, Eingabe bleibt unsichtbar).')
    print('Tipp: ein Satz, den du dir merken kannst, z. B. „Mein Jarvis wohnt in Knittelfeld!“')
    first = getpass.getpass('Passwort: ')
    second = getpass.getpass('Noch einmal: ')
    if first != second:
        raise SystemExit('Die beiden Eingaben stimmen nicht überein. Nichts geändert.')
    try:
        stored = access.hash_password(first)
    except ValueError as error:
        raise SystemExit(str(error) + ' Nichts geändert.')
    db = Database()
    db.setting_set('owner_password', stored)
    db.log_action('cli', 'server', 'password_set', {}, {'saved': True})
    print('Passwort gespeichert, Sir. Im Dashboard unter Einstellungen → „Mit Passwort anmelden“ verwenden.')


if __name__ == '__main__':
    main()
