"""Fire TV via authorized ADB; iPhone via manually opened Shortcuts links."""
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlencode

KEYS = {'home': '3', 'back': '4', 'up': '19', 'down': '20', 'left': '21', 'right': '22', 'select': '23', 'play_pause': '85', 'play': '126', 'pause': '127', 'next': '87', 'previous': '88', 'volume_up': '24', 'volume_down': '25', 'mute': '164'}


def adb(args):
    bundled = Path(__file__).resolve().parent / 'tools' / 'platform-tools' / ('adb.exe' if os.name == 'nt' else 'adb')
    executable = str(bundled) if bundled.is_file() else shutil.which('adb')
    if not executable:
        raise ValueError('ADB fehlt. Android Platform Tools installieren und zum PATH hinzufügen.')
    try:
        result = subprocess.run([executable, *args], shell=False, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=4)
    except subprocess.TimeoutExpired:
        raise ValueError('Fire-TV-Verbindung hat das Zeitlimit überschritten.')
    if result.returncode:
        raise ValueError('ADB fehlgeschlagen. Verbindung und Freigabe auf Fire TV prüfen.')
    return result.stdout[:100000]


def serial():
    value = os.environ.get('FIRE_TV_SERIAL', '')
    if not re.fullmatch(r'[a-zA-Z0-9._:\[\]-]{1,150}', value):
        raise ValueError('FIRE_TV_SERIAL in .env eintragen, exakt wie bei adb devices.')
    return value


def tv_command(*args):
    # ADB also invokes a remote shell: quote individual arguments there.
    return adb(['-s', serial(), 'shell', shlex.join(args)])


def quest_serial():
    value = os.environ.get('QUEST_SERIAL', '')
    if not re.fullmatch(r'[a-zA-Z0-9._:\[\]-]{1,150}', value):
        raise ValueError('QUEST_SERIAL fehlt. Quest per USB freigeben und Kennung aus adb devices eintragen.')
    return value


def quest_command(*args):
    return adb(['-s', quest_serial(), 'shell', shlex.join(args)])


def quest_list_apps():
    return [line[8:].strip() for line in quest_command('pm','list','packages').splitlines()
            if re.fullmatch(r'package:[A-Za-z0-9_.]+',line.strip())]


def quest_open_app(package):
    if package not in quest_list_apps():
        raise ValueError('Quest-App nicht installiert. Zuerst quest_list_apps verwenden.')
    output = quest_command('cmd','package','resolve-activity','--brief','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER',package)
    components = [line.strip() for line in output.splitlines() if re.fullmatch(r'[A-Za-z0-9_.$]+/[A-Za-z0-9_.$]+',line.strip())]
    if not components:
        raise ValueError('Keine startbare Quest-App-Aktivität gefunden.')
    output = quest_command('am','start','-W','-n',components[-1])
    if 'Status: ok' not in output:
        raise ValueError('Quest hat den Appstart nicht bestätigt.')
    return {'status':'activity_started','device':'quest','verification':'Android bestätigt den Activity-Start; sichtbare VR-Szene nicht geprüft.'}


def list_devices():
    state = 'not_configured'
    if os.environ.get('FIRE_TV_SERIAL'):
        try:
            state = 'online' if adb(['-s', serial(), 'get-state']).strip() == 'device' else 'offline'
        except ValueError:
            state = 'offline'
    quest_state = 'not_configured'
    if os.environ.get('QUEST_SERIAL'):
        try:
            quest_state = 'online' if adb(['-s',quest_serial(),'get-state']).strip() == 'device' else 'offline'
        except ValueError:
            quest_state = 'offline'
    return [{'id': 'pc', 'status': 'online', 'capabilities': ['open_app', 'open_url', 'search_web', 'device_info']},
            {'id': 'fire_tv', 'status': state, 'capabilities': ['tv_list_apps', 'tv_open_app', 'tv_remote_key'] if state == 'online' else []},
            {'id': 'iphone', 'status': 'manual_shortcuts', 'capabilities': ['iphone_shortcut_link'],
             'note': 'Keine Fernsteuerung. Link muss auf dem iPhone geöffnet werden; Kurzbefehl muss dort existieren.'},
            {'id':'quest','status':quest_state,'capabilities':['quest_list_apps','quest_open_app'] if quest_state=='online' else []}]


def tv_list_apps():
    return [line[8:].strip() for line in tv_command('pm', 'list', 'packages').splitlines()
            if re.fullmatch(r'package:[A-Za-z0-9_.]+', line.strip())]


def tv_open_app(package):
    if package not in tv_list_apps():
        raise ValueError('Package nicht installiert. Zuerst tv_list_apps verwenden.')
    output = tv_command('cmd', 'package', 'resolve-activity', '--brief', '-a', 'android.intent.action.MAIN', '-c', 'android.intent.category.LEANBACK_LAUNCHER', package)
    components = [line.strip() for line in output.splitlines() if re.fullmatch(r'[A-Za-z0-9_.$]+/[A-Za-z0-9_.$]+', line.strip())]
    if not components:
        raise ValueError('Keine startbare TV-Aktivität gefunden.')
    output = tv_command('am', 'start', '-W', '-n', components[-1])
    if 'Status: ok' not in output:
        raise ValueError('Fire TV hat den Appstart nicht bestätigt.')
    return {'status': 'activity_started', 'verification': 'Activity Manager bestätigt Start; Bildschirminhalt nicht geprüft.'}


def tv_remote_key(key):
    if key not in KEYS:
        raise ValueError('Unbekannte Fernbedienungstaste.')
    tv_command('input', 'keyevent', KEYS[key])
    return {'status': 'dispatched', 'verification': 'Taste übergeben; sichtbare Wirkung nicht überprüft. Lautstärke kann geräteabhängig wirkungslos sein.'}


def iphone_shortcut_link(name, text=''):
    allowed = [item.strip() for item in os.environ.get('IPHONE_SHORTCUTS', '').split(',') if item.strip()]
    if name not in allowed:
        raise ValueError('Kurzbefehl zuerst auf iPhone erstellen und in IPHONE_SHORTCUTS freigeben.')
    return {'status': 'manual_action_required', 'url': 'shortcuts://run-shortcut?' + urlencode({'name': name, 'input': 'text', 'text': text}),
            'verification': 'Nur Link erstellt. Auf dem iPhone antippen; keine Ausführung bestätigt.'}
