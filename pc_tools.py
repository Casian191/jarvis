"""Kontrollierte Dateiwerkzeuge und Hintergrundrecherche.

Zugriff nur auf den Arbeitsordner `workspace/` und auf Ordner, die in .env unter
JARVIS_ALLOWED_DIRS freigegeben sind (mehrere mit ; trennen), z. B.:
JARVIS_ALLOWED_DIRS=C:\\Users\\casia\\Desktop\\Minecraft-Projekt;D:\\Code
Relative Pfade beziehen sich auf `workspace/`, absolute Pfade müssen in einem freigegebenen Ordner liegen.
"""
import os
from pathlib import Path
import httpx
import ast
import uuid

WORKSPACE = Path(__file__).resolve().parent / 'workspace'
BLOCKED_SUFFIXES = {'.env', '.key', '.pem', '.pfx', '.p12', '.kdbx', '.sqlite', '.db'}
# Dateien mit Zugangsdaten (z. B. alte Migration.json mit Klartext-Passwörtern) sind immer gesperrt.
BLOCKED_NAMES = {'migration.json', 'credentials.json', 'secrets.json', 'agent.json', 'voice.json', 'phone.json',
                 'id_rsa', 'id_ecdsa', 'id_ed25519', 'known_hosts', 'authorized_keys'}


def allowed_roots():
    roots = [WORKSPACE.resolve()]
    for item in os.environ.get('JARVIS_ALLOWED_DIRS', '').split(';'):
        item = item.strip().strip('"')
        if item:
            folder = Path(item).expanduser()
            if folder.is_absolute() and folder.is_dir():
                roots.append(folder.resolve())
    return roots


def list_allowed_folders():
    return {'folders': [str(root) for root in allowed_roots()],
            'note': 'Weitere Ordner nur über JARVIS_ALLOWED_DIRS in .env auf dem PC freigeben.'}


def safe_path(path):
    candidate = Path(path)
    if candidate.is_absolute() or candidate.drive:
        result = candidate.resolve()
        base = next((root for root in allowed_roots() if result.is_relative_to(root)), None)
        if base is None:
            raise ValueError('Dieser Ordner ist nicht freigegeben. Erlaubt: ' + '; '.join(str(r) for r in allowed_roots()))
    else:
        base = WORKSPACE.resolve()
        result = (base / path).resolve()
        if not result.is_relative_to(base):
            raise ValueError('Dateizugriff ist auf freigegebene Ordner begrenzt.')
    if any(part.startswith('.') for part in result.relative_to(base).parts):
        raise ValueError('Versteckte Konfigurationsdateien sind nicht freigegeben.')
    if result.name.casefold() in BLOCKED_NAMES or result.name.casefold().startswith('.env'):
        raise ValueError('Zugangsdaten-Dateien sind gesperrt.')
    if result.suffix.casefold() in BLOCKED_SUFFIXES:
        raise ValueError('Schlüssel-, Passwort- und Datenbankdateien sind gesperrt.')
    return result


def shown(target):
    workspace = WORKSPACE.resolve()
    return str(target.relative_to(workspace)) if target.is_relative_to(workspace) else str(target)


def list_dir(path='.'):
    WORKSPACE.mkdir(exist_ok=True)
    target = safe_path(path)
    return [{'name': p.name, 'type': 'directory' if p.is_dir() else 'file'} for p in list(target.iterdir())[:200] if not p.name.startswith('.')]


def read_file(path):
    target = safe_path(path)
    if target.stat().st_size > 100000:
        raise ValueError('Datei zu groß (maximal 100 KB).')
    return target.read_text(encoding='utf-8')[:8000]


def write_file(path, content):
    target = safe_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open('x', encoding='utf-8') as file:
            file.write(content)
    except FileExistsError:
        raise ValueError('Datei existiert bereits. Einen neuen Dateinamen verwenden.')
    return {'status': 'created', 'path': shown(target), 'characters': len(content)}


def create_folder(path):
    """Legt einen Ordner (auch mit Unterordnern) in einem freigegebenen Bereich an."""
    target = safe_path(path)
    if target.exists():
        if target.is_dir():
            return {'status': 'exists', 'path': shown(target)}
        raise ValueError('Dort liegt bereits eine Datei mit diesem Namen.')
    target.mkdir(parents=True)
    return {'status': 'created', 'path': shown(target)}


def move_path(source, destination):
    """Verschiebt oder benennt eine Datei/einen Ordner um. Nie überschreiben, nur innerhalb freigegebener Ordner."""
    origin, target = safe_path(source), safe_path(destination)
    if not origin.exists():
        raise ValueError('Quelle nicht gefunden.')
    if origin in allowed_roots():
        raise ValueError('Ein freigegebener Hauptordner selbst kann nicht verschoben werden.')
    if target.exists() and target.is_dir():
        target = safe_path(str(target / origin.name))
    if target.exists():
        raise ValueError('Am Ziel existiert schon etwas mit diesem Namen – nichts überschrieben.')
    if origin.is_dir() and target.is_relative_to(origin):
        raise ValueError('Ein Ordner kann nicht in sich selbst verschoben werden.')
    target.parent.mkdir(parents=True, exist_ok=True)
    origin.rename(target)
    return {'status': 'moved', 'from': shown(origin), 'to': shown(target)}


def check_python(path):
    target = safe_path(path)
    if target.suffix != '.py':
        raise ValueError('Nur Python-Dateien können geprüft werden.')
    source = read_file(path)
    if target.stat().st_size > 8000:
        raise ValueError('Python-Prüfung unterstützt derzeit maximal 8000 Zeichen.')
    try:
        ast.parse(source, filename=path)
    except SyntaxError as error:
        return {'valid':False, 'line':error.lineno, 'column':error.offset, 'error':error.msg}
    return {'valid':True, 'verification':'Python-Syntax geprüft. Programm wurde nicht ausgeführt; Laufzeitverhalten nicht geprüft.'}


def edit_file(path, old_text, new_text):
    if not old_text:
        raise ValueError('Der zu ersetzende Text darf nicht leer sein.')
    target = safe_path(path)
    if target.stat().st_size > 100000:
        raise ValueError('Datei zu groß.')
    source = target.read_text(encoding='utf-8')
    if source.count(old_text) != 1:
        raise ValueError('Alter Text muss exakt einmal vorkommen. Datei zuerst lesen.')
    replacement = source.replace(old_text, new_text, 1)
    backup = safe_path('backups/'+uuid.uuid4().hex+'-'+target.name)
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_text(source, encoding='utf-8')
    target.write_text(replacement, encoding='utf-8')
    return {'status':'updated', 'path':shown(target), 'backup':shown(backup), 'characters':len(replacement)}


def get_weather(city):
    with httpx.Client(timeout=3) as client:
        geo = client.get('https://geocoding-api.open-meteo.com/v1/search', params={'name': city, 'count': 1, 'language': 'de'})
        geo.raise_for_status()
        places = geo.json().get('results', [])
        if not places:
            raise ValueError('Ort nicht gefunden.')
        place = places[0]
        weather = client.get('https://api.open-meteo.com/v1/forecast', params={'latitude': place['latitude'], 'longitude': place['longitude'], 'timezone': 'auto', 'forecast_days': 3, 'current': 'temperature_2m,weather_code,wind_speed_10m', 'daily': 'temperature_2m_max,temperature_2m_min,precipitation_probability_max'})
        weather.raise_for_status()
        return {'city': place['name'], 'country': place.get('country'), 'source': 'Open-Meteo', **weather.json()}


def web_search(query):
    try:
        from ddgs import DDGS
    except ImportError:
        return simple_search(query)
    results = DDGS(timeout=5).text(query, max_results=5)
    return [{'title': str(r.get('title', ''))[:200], 'url': str(r.get('href', ''))[:1000], 'text': str(r.get('body', ''))[:1000]} for r in results][:5]


def simple_search(query):
    from html.parser import HTMLParser
    from urllib.parse import urlparse, parse_qs
    class Results(HTMLParser):
        def __init__(self):
            super().__init__();self.rows=[];self.active=None
        def handle_starttag(self,tag,attrs):
            attributes=dict(attrs)
            if tag=='a' and 'result__a' in attributes.get('class','').split():
                href=attributes.get('href','')
                if href.startswith('//'):href='https:'+href
                parsed=urlparse(href)
                target=parse_qs(parsed.query).get('uddg',[href])[0]
                if urlparse(target).scheme in ('https','http'):
                    self.active={'title':'','url':target[:1000]};self.rows.append(self.active)
        def handle_data(self,data):
            if self.active is not None:self.active['title']=(self.active['title']+data)[:200]
        def handle_endtag(self,tag):
            if tag=='a':self.active=None
    response=httpx.get('https://html.duckduckgo.com/html/',params={'q':query},timeout=5,headers={'User-Agent':'Mozilla/5.0'})
    response.raise_for_status()
    parser=Results();parser.feed(response.text[:500000])
    return parser.rows[:5] or {'error':'Suchdienst liefert keine Ergebnisse oder blockiert die Anfrage.'}
