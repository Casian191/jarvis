"""Windows-Desktopwerkzeuge. Keine beliebigen Shellbefehle."""
import os
import ctypes
import subprocess
from pathlib import Path


def gui():
    if os.name != 'nt':
        raise ValueError('PC-Steuerung benötigt Windows auf dem JARVIS-Gerät.')
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.2
    return pyautogui


def list_windows():
    if os.name != 'nt':
        raise ValueError('Fenstersteuerung benötigt Windows.')
    from ctypes import wintypes
    user = ctypes.windll.user32
    user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    windows = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(handle, _):
        length = user.GetWindowTextLengthW(handle)
        if user.IsWindowVisible(handle) and length:
            text = ctypes.create_unicode_buffer(length+1)
            user.GetWindowTextW(handle, text, length+1)
            windows.append({'id': str(handle), 'title': text.value[:300]})
        return True
    user.EnumWindows(callback_type(callback), 0)
    return windows[:100]


def window_action(window_id, action):
    if window_id not in {w['id'] for w in list_windows()}:
        raise ValueError('Fenster nicht vorhanden. Zuerst list_windows verwenden.')
    if action not in ('focus', 'minimize', 'maximize', 'restore'):
        raise ValueError('Unbekannte Fensteraktion.')
    from ctypes import wintypes
    handle = int(window_id)
    user = ctypes.windll.user32
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.GetForegroundWindow.restype = wintypes.HWND
    user.ShowWindow(handle, {'focus':9, 'minimize':6, 'maximize':3, 'restore':9}[action])
    if action == 'focus':
        user.SetForegroundWindow(handle)
        if user.GetForegroundWindow() != handle:
            raise ValueError('Windows hat das Aktivieren des Fensters nicht bestätigt.')
    return {'status':'dispatched', 'action':action, 'window_id':window_id,
            'verification':'Fenster aktiviert' if action=='focus' else 'Fensteraktion übergeben; Zustand nicht geprüft.'}


def screen_info():
    width, height = gui().size()
    return {'width':width, 'height':height, 'note':'Keine Bildschirmanalyse. Koordinaten müssen bekannt sein.'}


def click(x, y):
    try:
        x, y = int(x), int(y)
    except ValueError:
        raise ValueError('Koordinaten müssen ganze Zahlen sein.')
    tool = gui()
    width, height = tool.size()
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError('Koordinaten liegen außerhalb des Bildschirms.')
    tool.click(x, y)
    return {'status':'dispatched', 'verification':'Klick gesendet, Wirkung nicht geprüft.'}


def type_text(text):
    tool = gui()
    if len(text) > 2000:
        raise ValueError('Text darf maximal 2000 Zeichen haben.')
    # Unicode text via clipboard; never send Enter automatically.
    import pyperclip
    previous = pyperclip.paste()
    try:
        pyperclip.copy(text)
        tool.hotkey('ctrl', 'v')
        import time
        time.sleep(0.3)
    finally:
        pyperclip.copy(previous)
    return {'status':'dispatched', 'verification':'Text eingefügt, Zielinhalt nicht geprüft. Keine Eingabetaste gesendet.'}


def media_key(action):
    allowed = {'play_pause':'playpause', 'next':'nexttrack', 'previous':'prevtrack', 'volume_up':'volumeup', 'volume_down':'volumedown', 'mute':'volumemute'}
    if action not in allowed:
        raise ValueError('Unbekannte Medienaktion.')
    gui().press(allowed[action])
    return {'status':'dispatched', 'verification':'Medientaste gesendet, Wiedergabe nicht geprüft.'}


def shutdown_pc():
    if os.name != 'nt':
        raise ValueError('Herunterfahren ist nur für diesen Windows-PC eingerichtet.')
    executable=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'shutdown.exe'
    result=subprocess.run([str(executable),'/s','/t','60'],shell=False,capture_output=True,timeout=5)
    if result.returncode:
        raise ValueError('Windows hat das Herunterfahren nicht bestätigt.')
    return {'status':'shutdown_scheduled','verification':'Windows hat Herunterfahren in 60 Sekunden eingeplant.'}


def cancel_shutdown():
    if os.name != 'nt':
        raise ValueError('Diese Funktion benötigt Windows.')
    executable=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'shutdown.exe'
    result=subprocess.run([str(executable),'/a'],shell=False,capture_output=True,timeout=5)
    if result.returncode:
        raise ValueError('Kein geplanter Shutdown konnte abgebrochen werden.')
    return {'status':'shutdown_cancelled'}


def open_camera():
    """Open the visible Windows Camera application on an explicit command."""
    if os.name != 'nt':
        raise ValueError('Die PC-Kamera benoetigt den Windows-PC, Sir.')
    try:
        os.startfile('microsoft.windows.camera:')
    except OSError:
        raise ValueError('Windows-Kamera konnte nicht geoeffnet werden, Sir. Kamera-App und Windows-Kameraberechtigung pruefen.') from None
    return {'status':'dispatched','note':'Windows-Kamera-App gestartet. Kamerabild und aktive Aufnahme sind nicht verifiziert. Kein Bild wurde an die KI gesendet.'}
