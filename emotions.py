"""Emotionen: JARVIS wählt pro Antwort eine Stimmung, die Kugel nimmt deren Farbe an.

Sir legt die Emotionen selbst an (Dashboard → Emotionen). Gespeichert in der Datenbank (Einstellung „emotions“).
Die KI stellt jeder Antwort einen Tag wie „[freude]“ voran; der Server entfernt ihn vor Anzeige und Sprachausgabe.
"""
import re

DEFAULTS = [
    {'name': 'neutral', 'color': '#ff5c2a', 'description': 'Grundstimmung, sachlich'},
    {'name': 'freude', 'color': '#ffc233', 'description': 'gute Nachrichten, Begrüßung, Lob'},
    {'name': 'humor', 'color': '#3ddc84', 'description': 'Witz, trockene Ironie'},
    {'name': 'nachdenklich', 'color': '#9b6bff', 'description': 'überlegt, analysiert, plant'},
    {'name': 'sorge', 'color': '#ff2d55', 'description': 'Warnung, Fehler, Problem, Gefahr'},
    {'name': 'ruhig', 'color': '#3b9bff', 'description': 'beruhigend, leise, Ruhemodus'},
    {'name': 'stolz', 'color': '#00e5ff', 'description': 'Aufgabe erfolgreich erledigt'},
]
NAME = re.compile(r'^[a-zäöüß][a-zäöüß_-]{0,23}$')
COLOR = re.compile(r'^#[0-9a-f]{6}$')
TAG = re.compile(r'^\s*\[\[?\s*([A-Za-zÄÖÜäöüß_-]{1,24})\s*\]?\]\s*[:\-–]?\s*')


def load(db):
    try:
        items = db.setting_get('emotions')
    except Exception:
        items = None
    return items if isinstance(items, list) and items else [dict(item) for item in DEFAULTS]


def validate(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 16:
        raise ValueError('Es sind 1 bis 16 Emotionen erlaubt.')
    result, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Ungültiger Eintrag.')
        name = str(item.get('name', '')).strip().casefold()
        color = str(item.get('color', '')).strip().casefold()
        description = str(item.get('description', '')).strip()[:120]
        if not NAME.fullmatch(name):
            raise ValueError(f'Ungültiger Name „{name}“: nur Kleinbuchstaben, 1–24 Zeichen, ohne Leerzeichen.')
        if not COLOR.fullmatch(color):
            raise ValueError(f'Ungültige Farbe bei „{name}“ (Format #rrggbb).')
        if name in seen:
            raise ValueError(f'„{name}“ ist doppelt.')
        seen.add(name)
        result.append({'name': name, 'color': color, 'description': description})
    if 'neutral' not in seen:
        raise ValueError('Die Emotion „neutral“ (Grundfarbe) muss bleiben.')
    return result


def save(db, items):
    clean = validate(items)
    db.setting_set('emotions', clean)
    return clean


def prompt_hint(items):
    choices = '; '.join(f"{item['name']} ({item['description']})" if item['description'] else item['name'] for item in items)
    return (' Beginne JEDE Antwort mit genau einem Stimmungs-Tag in eckigen Klammern, passend zu Inhalt und Ton, '
            'z. B. [neutral]. Erlaubte Tags: ' + choices + '. Der Tag wird nicht angezeigt oder vorgelesen.')


def extract(answer, items):
    """Entfernt den Stimmungs-Tag am Anfang. Liefert (Antwort ohne Tag, Emotion)."""
    names = {item['name'] for item in items}
    match = TAG.match(answer or '')
    if not match:
        return answer, 'neutral'
    name = match.group(1).casefold()
    return answer[match.end():].lstrip(), (name if name in names else 'neutral')
