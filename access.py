"""Geräte-Anmeldung und Rollen.

Rollen:
  owner    – du selbst (Haupt-Zugangscode JARVIS_TOKEN): alles, inklusive Geräte koppeln
  device   – gekoppelte Geräte (Handy, Laptop, iPhone): Chat, Sprache, Status, Aufgaben
  readonly – nur ansehen (z. B. Anzeige auf Fire TV): Status, Telemetrie, Protokoll
  agent    – Windows-Agent auf dem PC: nur die Agent-Verbindung, keine Chats
"""
import hashlib
import secrets
import threading
import time
import uuid

ROLES = ('owner', 'device', 'readonly', 'agent')
KINDS = ('pc_agent', 'android', 'iphone', 'laptop', 'quest', 'browser', 'fire_tv')
CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'  # ohne 0/O und 1/I
_last_seen_write = {}


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


class Pairing:
    """Einmal-Codes zum Koppeln: 10 Minuten gültig, einmal verwendbar, mit Fehlversuchs-Sperre."""
    def __init__(self, database, lifetime=600):
        self.db, self.lifetime = database, lifetime
        self.codes = {}
        self.failures = []
        self.lock = threading.RLock()

    def create_code(self, name, kind, role):
        name = (name or '').strip()
        if not 1 <= len(name) <= 60:
            raise ValueError('Gerätename muss 1 bis 60 Zeichen haben.')
        if kind not in KINDS:
            raise ValueError('Unbekannter Gerätetyp.')
        if role not in ('device', 'readonly', 'agent'):
            raise ValueError('Rolle muss device, readonly oder agent sein.')
        if kind == 'pc_agent':
            role = 'agent'
        elif role == 'agent':
            raise ValueError('Die Rolle agent ist nur für den Windows-Agent (pc_agent).')
        code = ''.join(secrets.choice(CODE_ALPHABET) for _ in range(10))
        with self.lock:
            now = time.time()
            self.codes = {k: v for k, v in self.codes.items() if v['expires'] > now}
            if len(self.codes) >= 20:
                raise ValueError('Zu viele offene Kopplungscodes. Bitte kurz warten.')
            self.codes[code] = {'name': name, 'kind': kind, 'role': role, 'expires': now + self.lifetime}
        return {'code': code, 'expires_in': self.lifetime, 'name': name, 'kind': kind, 'role': role}

    def redeem(self, code):
        code = (code or '').strip().upper().replace('-', '').replace(' ', '')
        with self.lock:
            now = time.time()
            self.failures = [t for t in self.failures if now - t < 300]
            if len(self.failures) >= 10:
                raise PermissionError('Zu viele Fehlversuche. In 5 Minuten erneut versuchen.')
            entry = self.codes.pop(code, None)
            if not entry or entry['expires'] < now:
                self.failures.append(now)
                raise PermissionError('Kopplungscode ungültig oder abgelaufen.')
        token = secrets.token_urlsafe(32)
        device_id = uuid.uuid4().hex[:16]
        self.db.device_add(device_id, entry['name'], entry['kind'], entry['role'], token_hash(token))
        return {'device_id': device_id, 'token': token, 'name': entry['name'], 'kind': entry['kind'], 'role': entry['role']}


def identify(database, owner_token, presented):
    """Liefert {'id','name','kind','role'} oder None."""
    if not isinstance(presented, str) or not presented:
        return None
    if secrets.compare_digest(presented.encode(), owner_token.encode()):
        return {'id': 'owner', 'name': 'Sir', 'kind': 'owner', 'role': 'owner'}
    try:
        device = database.device_by_hash(token_hash(presented))
    except Exception:
        return None
    if not device:
        return None
    now = time.monotonic()
    if now - _last_seen_write.get(device['id'], -1e9) > 60:  # nicht bei jeder Anfrage schreiben
        _last_seen_write[device['id']] = now
        try:
            database.device_seen(device['id'])
        except Exception:
            pass
    return {'id': device['id'], 'name': device['name'], 'kind': device['kind'], 'role': device['role']}
