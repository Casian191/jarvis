"""Startet kostenlosen HTTPS-Quick-Tunnel; nur eigene Prozesse beenden."""
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import httpx
from public_gateway import config

ROOT=Path(__file__).resolve().parent


def wait_for(url):
    for _ in range(30):
        try:
            if httpx.get(url,timeout=2).status_code==200:return
        except httpx.HTTPError:pass
        time.sleep(.3)
    raise RuntimeError('Lokaler JARVIS-Start fehlgeschlagen.')


def run():
    owned=[]
    null=subprocess.DEVNULL
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    try:
        values=config()
        try:
            response=httpx.get('http://127.0.0.1:8000/api/status',headers={'Authorization':'Bearer '+values.get('JARVIS_TOKEN','')},timeout=2)
        except httpx.HTTPError:response=None
        if response is None:
            env=dict(os.environ,JARVIS_HOST='127.0.0.1',JARVIS_SSL_CERT='',JARVIS_SSL_KEY='',JARVIS_PHONE_AUTOSTART='false')
            owned.append(subprocess.Popen([sys.executable,str(ROOT/'main.py'),'--web'],cwd=ROOT,env=env,stdout=null,stderr=null,creationflags=flags))
            wait_for('http://127.0.0.1:8000/')
            response=httpx.get('http://127.0.0.1:8000/api/status',headers={'Authorization':'Bearer '+values.get('JARVIS_TOKEN','')},timeout=3)
        if response.status_code!=200:
            raise RuntimeError('Laufender Server und Zugangscode passen nicht zusammen. JARVIS neu starten.')
        # Avoid exposing a different service already occupying the relay port.
        import socket
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',8001))
        owned.append(subprocess.Popen([sys.executable,str(ROOT/'public_gateway.py')],cwd=ROOT,stdout=null,stderr=null,creationflags=flags))
        wait_for('http://127.0.0.1:8001/')
        binary=ROOT/'tools'/'cloudflared'/'cloudflared.exe'
        tunnel=subprocess.Popen([str(binary),'tunnel','--url','http://127.0.0.1:8001','--no-autoupdate'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=flags)
        owned.append(tunnel)
        for line in tunnel.stdout:
            match=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com',line)
            if match:
                (ROOT/'data').mkdir(exist_ok=True)
                (ROOT/'data'/'public_url.txt').write_text(match[0],encoding='utf-8')
                print('JARVIS-Adresse: '+match[0],flush=True)
                print('Öffentlicher Zugangscode: in .env unter JARVIS_PUBLIC_TOKEN.',flush=True)
                print('Zum Beenden Strg+C. Der Link ändert sich beim nächsten Tunnelstart.',flush=True)
        if tunnel.wait()!=0:raise RuntimeError('Cloudflare-Tunnel beendet. Netzwerkverbindung prüfen.')
    finally:
        for process in reversed(owned):
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.kill()


if __name__=='__main__':
    try:run()
    except KeyboardInterrupt:print('Öffentlicher Zugriff beendet.')
    except (RuntimeError,OSError,httpx.HTTPError) as error:raise SystemExit(str(error))
