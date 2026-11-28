"""Datenbank-Schicht: SQLite lokal, MySQL/MariaDB auf dem Server.

Auswahl über DATABASE_URL in .env, zum Beispiel:
  (leer)                                            -> data/jarvis.db (SQLite)
  mysql+pymysql://jarvis:PASSWORT@127.0.0.1/jarvis  -> MySQL/MariaDB
"""
import json
import os
import threading
import time
from pathlib import Path

from sqlalchemy import (Boolean, Column, Float, Integer, MetaData, String, Table, Text,
                        create_engine, delete, event, insert, select, update)
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parent
metadata = MetaData()

memories = Table('memories', metadata,
    Column('key', String(200), primary_key=True),
    Column('value', Text, nullable=False),
    Column('category', String(50), nullable=False, default='USER'),
    Column('created', Float, nullable=False),
    Column('updated', Float, nullable=False))

messages = Table('messages', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('session', String(100), nullable=False, index=True),
    Column('role', String(20), nullable=False),
    Column('content', Text, nullable=False),
    Column('device', String(30), nullable=False, default='pc'),
    Column('created', Float, nullable=False))

action_log = Table('action_log', metadata,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('created', Float, nullable=False, index=True),
    Column('session', String(100), nullable=False),
    Column('device', String(30), nullable=False),
    Column('tool', String(80), nullable=False),
    Column('args', Text, nullable=False),
    Column('result', Text, nullable=False),
    Column('approved', Boolean, nullable=False, default=False),
    Column('ok', Boolean, nullable=False, default=True))

# Vorbereitet für M2 (Gerätekopplung, Rollen).
devices = Table('devices', metadata,
    Column('id', String(64), primary_key=True),
    Column('name', String(100), nullable=False),
    Column('kind', String(30), nullable=False),
    Column('role', String(20), nullable=False, default='device'),
    Column('token_hash', String(128), nullable=False),
    Column('created', Float, nullable=False),
    Column('last_seen', Float, nullable=True))

settings = Table('settings', metadata,
    Column('key', String(100), primary_key=True),
    Column('value', Text, nullable=False))


def default_url():
    configured = os.environ.get('DATABASE_URL', '').strip()
    if configured:
        return configured
    return URL.create('sqlite', database=str(ROOT / 'data' / 'jarvis.db'))


def _short(value, limit):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text[:limit]


class Database:
    def __init__(self, url=None):
        url = make_url(url or default_url())
        options = {'pool_pre_ping': True}
        if url.get_backend_name() == 'sqlite':
            if url.database and url.database != ':memory:':
                Path(url.database).parent.mkdir(parents=True, exist_ok=True)
            options['connect_args'] = {'check_same_thread': False}
        elif url.get_backend_name() == 'mysql' and 'charset' not in url.query:
            url = url.update_query_dict({'charset': 'utf8mb4'})
        self.backend = url.get_backend_name()
        self.engine = create_engine(url, **options)
        if self.backend == 'sqlite':
            @event.listens_for(self.engine, 'connect')
            def _pragmas(connection, _):
                cursor = connection.cursor()
                cursor.execute('PRAGMA journal_mode=WAL')
                cursor.execute('PRAGMA busy_timeout=5000')
                cursor.close()
        self.lock = threading.RLock()
        metadata.create_all(self.engine)

    # --- Gedächtnis ---------------------------------------------------
    def memory_put(self, key, value, category='USER'):
        now = time.time()
        with self.lock, self.engine.begin() as con:
            exists = con.execute(select(memories.c.key).where(memories.c.key == key)).first()
            if exists:
                con.execute(update(memories).where(memories.c.key == key).values(value=value, category=category, updated=now))
            else:
                con.execute(insert(memories).values(key=key, value=value, category=category, created=now, updated=now))

    def memory_all(self):
        with self.engine.connect() as con:
            rows = con.execute(select(memories.c.key, memories.c.value, memories.c.category).order_by(memories.c.key)).all()
        return {row.key: {'value': row.value, 'category': row.category} for row in rows}

    def memory_delete(self, key):
        with self.lock, self.engine.begin() as con:
            return con.execute(delete(memories).where(memories.c.key == key)).rowcount > 0

    def memory_clear(self):
        with self.lock, self.engine.begin() as con:
            con.execute(delete(memories))

    def memory_list(self, query=''):
        with self.engine.connect() as con:
            rows = con.execute(select(memories).order_by(memories.c.updated.desc())).mappings().all()
        needle = query.casefold()
        return [dict(row) for row in rows
                if needle in (row['key'] + ' ' + row['value'] + ' ' + row['category']).casefold()]

    def import_memories(self, items, overwrite=False):
        """items: {key: {value, category}} oder [{key, value, category}]. Liefert Anzahl übernommener Einträge."""
        if isinstance(items, dict):
            items = [{'key': k, **v} for k, v in items.items() if isinstance(v, dict)]
        if not isinstance(items, list):
            raise ValueError('Ungültiges Importformat.')
        existing = self.memory_all()
        count = 0
        for item in items[:5000]:
            if not isinstance(item, dict):
                continue
            key, value = str(item.get('key', ''))[:200].strip(), str(item.get('value', ''))[:4000]
            if not key or not value or (key in existing and not overwrite):
                continue
            self.memory_put(key, value, str(item.get('category') or 'USER')[:50])
            count += 1
        return count

    def export_data(self):
        with self.engine.connect() as con:
            chat = con.execute(select(messages).order_by(messages.c.id.desc()).limit(5000)).mappings().all()
            config = con.execute(select(settings)).mappings().all()
        return {'format': 'jarvis-backup', 'version': 1, 'created': time.time(),
                'memories': self.memory_list(),
                'settings': {row['key']: json.loads(row['value']) for row in config},
                'messages': [dict(row) for row in reversed(chat)]}

    def backup(self, folder, keep=14):
        """Sicherung als JSON (funktioniert mit SQLite und MySQL) plus Kopie der SQLite-Datei."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime('%Y%m%d-%H%M%S')
        target = folder / ('jarvis-' + stamp + '.json')
        target.write_text(json.dumps(self.export_data(), ensure_ascii=False, indent=1), encoding='utf-8')
        if self.backend == 'sqlite':
            import sqlite3
            raw = self.engine.raw_connection()
            copy = sqlite3.connect(folder / ('jarvis-' + stamp + '.db'))
            try:
                raw.driver_connection.backup(copy)
            finally:
                copy.close()
                raw.close()
        for pattern in ('jarvis-*.json', 'jarvis-*.db'):
            for old in sorted(folder.glob(pattern))[:-keep]:
                old.unlink(missing_ok=True)
        return target

    def import_json_memory(self, path):
        """Übernimmt ein altes data/memory.json einmalig; die Datei wird umbenannt, nicht gelöscht."""
        path = Path(path)
        if not path.exists():
            return 0
        data = json.loads(path.read_text(encoding='utf-8') or '{}')
        existing = self.memory_all()
        count = 0
        for key, item in data.items():
            if key not in existing and isinstance(item, dict) and 'value' in item:
                self.memory_put(key, str(item['value']), str(item.get('category', 'USER')))
                count += 1
        path.replace(path.with_name(path.name + '.migrated'))
        return count

    # --- Gesprächsverlauf ---------------------------------------------
    def add_message(self, session, role, content, device='pc'):
        with self.engine.begin() as con:
            con.execute(insert(messages).values(session=session[:100], role=role, content=content,
                                                device=device[:30], created=time.time()))

    def recent_messages(self, session, limit=20):
        with self.engine.connect() as con:
            rows = con.execute(select(messages.c.role, messages.c.content).where(messages.c.session == session)
                               .order_by(messages.c.id.desc()).limit(limit)).all()
        return [{'role': row.role, 'content': row.content} for row in reversed(rows)]

    def clear_messages(self, session=None):
        with self.lock, self.engine.begin() as con:
            statement = delete(messages) if session is None else delete(messages).where(messages.c.session == session)
            con.execute(statement)

    # --- Aktionsprotokoll ---------------------------------------------
    def log_action(self, session, device, tool, args, result, approved=False):
        ok = not (isinstance(result, dict) and 'error' in result)
        with self.engine.begin() as con:
            con.execute(insert(action_log).values(created=time.time(), session=session[:100], device=device[:30],
                tool=tool[:80], args=_short(args, 4000), result=_short(result, 4000), approved=bool(approved), ok=ok))

    def actions(self, limit=100):
        with self.engine.connect() as con:
            rows = con.execute(select(action_log).order_by(action_log.c.id.desc()).limit(limit)).mappings().all()
        return [dict(row) for row in rows]

    # --- Geräte -------------------------------------------------------
    def device_add(self, device_id, name, kind, role, token_hash):
        with self.lock, self.engine.begin() as con:
            con.execute(insert(devices).values(id=device_id, name=name[:100], kind=kind[:30], role=role[:20],
                                               token_hash=token_hash, created=time.time(), last_seen=None))

    def device_by_hash(self, token_hash):
        with self.engine.connect() as con:
            row = con.execute(select(devices).where(devices.c.token_hash == token_hash)).mappings().first()
        return dict(row) if row else None

    def device_seen(self, device_id):
        with self.engine.begin() as con:
            con.execute(update(devices).where(devices.c.id == device_id).values(last_seen=time.time()))

    def device_list(self):
        with self.engine.connect() as con:
            rows = con.execute(select(devices.c.id, devices.c.name, devices.c.kind, devices.c.role,
                                      devices.c.created, devices.c.last_seen).order_by(devices.c.created)).mappings().all()
        return [dict(row) for row in rows]

    def device_remove(self, device_id):
        with self.lock, self.engine.begin() as con:
            return con.execute(delete(devices).where(devices.c.id == device_id)).rowcount > 0

    # --- Einstellungen ------------------------------------------------
    def setting_get(self, key, default=None):
        with self.engine.connect() as con:
            row = con.execute(select(settings.c.value).where(settings.c.key == key)).first()
        return json.loads(row.value) if row else default

    def setting_set(self, key, value):
        text = json.dumps(value, ensure_ascii=False)
        with self.lock, self.engine.begin() as con:
            if con.execute(select(settings.c.key).where(settings.c.key == key)).first():
                con.execute(update(settings).where(settings.c.key == key).values(value=text))
            else:
                con.execute(insert(settings).values(key=key, value=text))
