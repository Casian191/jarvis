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
MIN_PASSWORD = 10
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


# --- Passwort-Anmeldung (Sir legt das Passwort selbst fest; gespeichert wird nur ein scrypt-Hash) ---
import base64
import hmac


def hash_password(password):
    if len(password) < MIN_PASSWORD:
        raise ValueError(f'Das Passwort muss mindestens {MIN_PASSWORD} Zeichen haben.')
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024)
    return {'scheme': 'scrypt', 'n': 2**15, 'r': 8, 'p': 1,
            'salt': base64.b64encode(salt).decode(), 'hash': base64.b64encode(digest).decode()}


def check_password(password, stored):
    if not isinstance(stored, dict) or stored.get('scheme') != 'scrypt':
        return False
    try:
        digest = hashlib.scrypt(password.encode('utf-8'), salt=base64.b64decode(stored['salt']),
                                n=stored['n'], r=stored['r'], p=stored['p'], maxmem=64 * 1024 * 1024)
    except (ValueError, KeyError, TypeError):
        return False
    return hmac.compare_digest(digest, base64.b64decode(stored['hash']))


class LoginGuard:
    """Sperre gegen Ausprobieren: 5 Fehlversuche pro Adresse oder 20 insgesamt in 15 Minuten."""
    def __init__(self, per_address=5, total=20, window=900):
        self.per_address, self.total, self.window = per_address, total, window
        self.failures = []
        self.lock = threading.RLock()

    def _recent(self):
        now = time.time()
        self.failures = [(t, a) for t, a in self.failures if now - t < self.window]
        return self.failures

    def blocked(self, address):
        with self.lock:
            recent = self._recent()
            return len(recent) >= self.total or sum(1 for _, a in recent if a == address) >= self.per_address

    def fail(self, address):
        with self.lock:
            self._recent().append((time.time(), address))

    def reset(self, address):
        with self.lock:
            self.failures = [(t, a) for t, a in self._recent() if a != address]


def create_login(database, name):
    """Neue Browser-Anmeldung mit Rolle owner. Liefert den Gerätezugang (wird im Browser gespeichert)."""
    token = secrets.token_urlsafe(32)
    device_id = uuid.uuid4().hex[:16]
    database.device_add(device_id, name[:60], 'browser', 'owner', token_hash(token))
    return {'device_id': device_id, 'token': token}
