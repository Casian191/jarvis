"""Sprachaufruf für das lokale Dashboard auf einem bereits laufenden PC."""
import os
from pathlib import Path
import subprocess
import sys
import time
import webbrowser
import httpx


def open_dashboard():
    url='http://127.0.0.1:8000'
    try:
        response=httpx.get(url,timeout=2)
        if not response.is_success or 'JARVIS' not in response.text:
            raise ValueError('Port 8000 wird von einem anderen Dienst benutzt.')
    except httpx.HTTPError:
        root=Path(__file__).resolve().parent
        subprocess.Popen([sys.executable,str(root/'main.py'),'--web'],cwd=root,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        for _ in range(15):
            time.sleep(0.5)
            try:
                response=httpx.get(url,timeout=1)
                if response.is_success and 'JARVIS' in response.text:
                    break
            except httpx.HTTPError:
                pass
        else:
            raise ValueError('Dashboard konnte nicht gestartet werden.')
    if not webbrowser.open(url):
        raise ValueError('Browserstart konnte nicht übergeben werden.')
