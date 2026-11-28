import os
from pathlib import Path
import subprocess
import sys
import phone_status


def start():
    if os.name!='nt' or os.environ.get('JARVIS_PHONE_AUTOSTART','true').casefold()!='true':return None
    if not os.environ.get('JARVIS_SIP_IDENTITY') or not os.environ.get('JARVIS_SIP_TARGET'):return None
    if phone_status.read()['online']:
        print('Telefonagent läuft bereits; Dashboard verwendet seinen Status.')
        return None
    print('Linphone-Telefonagent startet mit dem Dashboard. Passwortabfrage folgt in diesem Fenster.',flush=True)
    root=Path(__file__).resolve().parent
    env=dict(os.environ,JARVIS_PHONE_BACKEND_URL='http://127.0.0.1:8000')
    return subprocess.Popen([sys.executable,str(root/'linphone_jarvis.py'),'--ask-password'],cwd=root,env=env)


def stop(process):
    if process and process.poll() is None:
        try:process.wait(timeout=3)
        except subprocess.TimeoutExpired:process.terminate()
