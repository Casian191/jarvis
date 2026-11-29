"""JARVIS Windows-Agent: verbindet den Heim-PC ausgehend mit dem JARVIS-Server.

Einmal koppeln (Code vorher im Dashboard unter Einstellungen → Geräte koppeln erzeugen, Typ „Windows-PC (Agent)“):
    python windows_agent.py --pair ABCD234XYZ --server https://dein-server.de
Danach starten:
    python windows_agent.py

Sicherheit:
- Am PC wird kein Port geöffnet; der Agent baut die Verbindung selbst auf.
- Nur die Werkzeuge aus remote_pc.PC_TOOLS, mit denselben Prüfungen wie lokal (main.execute).
- Klicken, Tippen, Bildschirm und Herunterfahren nur mit Bestätigung, die vom Server mitgeschickt wird.
- Dateien nur im Arbeitsordner und in JARVIS_ALLOWED_DIRS (in der .env dieses PCs).
- Jede Aktion wird lokal in data/agent_actions.log protokolliert.
- „Stopp JARVIS“ verwirft alle wartenden Aufträge sofort.
"""
import argparse
import asyncio
import ipaddress
import json
import os
import ssl
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / 'data' / 'agent.json'
LOG = ROOT / 'data' / 'agent_actions.log'
TELEMETRY_FIELDS = ('cpu_percent', 'ram_percent', 'battery_percent', 'charging', 'cores', 'temperature_c',
                    'network_bytes_per_second', 'processor', 'architecture', 'os_version', 'physical_cores', 'threads',
                    'cpu_frequency_mhz', 'ram_total_bytes', 'ram_used_bytes', 'ram_available_bytes',
                    'disk_total_bytes', 'disk_free_bytes', 'gpu_names', 'temperature_sensors')


def trusted_plain_host(host):
    """Unverschlüsseltes ws:// nur lokal oder im Tailscale-Netz (dort verschlüsselt WireGuard)."""
    if not host:
        return False
    if host in ('localhost', '127.0.0.1', '::1') or host.endswith('.ts.net'):
        return True
    try:
        return ipaddress.ip_address(host) in ipaddress.ip_network('100.64.0.0/10')
    except ValueError:
        return False


def base_url(server):
    parsed = urlparse(server.strip().rstrip('/'))
    if parsed.scheme == 'https' or (parsed.scheme == 'http' and trusted_plain_host(parsed.hostname)):
        return parsed.scheme + '://' + parsed.netloc
    raise SystemExit('Server-Adresse muss mit https:// beginnen (http:// nur über Tailscale oder localhost).')


def ws_url(server):
    url = base_url(server)
    return ('wss://' if url.startswith('https://') else 'ws://') + url.split('://', 1)[1] + '/ws/agent'


def tls_context():
    if not os.environ.get('JARVIS_SERVER_CA'):
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=os.environ['JARVIS_SERVER_CA'])


def load_config():
    if not CONFIG.exists():
        raise SystemExit('Agent ist noch nicht gekoppelt. Zuerst: python windows_agent.py --pair CODE --server https://…')
    data = json.loads(CONFIG.read_text(encoding='utf-8'))
    if not data.get('server') or not data.get('token'):
        raise SystemExit('data/agent.json ist unvollständig. Neu koppeln.')
    return data


def save_config(server, token, device_id):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({'server': server, 'token': token, 'device_id': device_id}), encoding='utf-8')


def pair(code, server):
    import httpx
    url = base_url(server)
    verify = os.environ.get('JARVIS_SERVER_CA') or True
    response = httpx.post(url + '/api/devices/pair', json={'code': code}, timeout=15, verify=verify)
    if response.status_code != 200:
        detail = response.json().get('detail', 'Kopplung fehlgeschlagen.') if response.headers.get('content-type', '').startswith('application/json') else 'Kopplung fehlgeschlagen.'
        raise SystemExit('Kopplung fehlgeschlagen: ' + str(detail))
    data = response.json()
    if data.get('role') != 'agent':
        raise SystemExit('Dieser Code ist nicht für einen Windows-Agent. Im Dashboard Typ „Windows-PC (Agent)“ wählen.')
    save_config(url, data['token'], data['device_id'])
    print('Gekoppelt als „' + data['name'] + '“. Start mit: python windows_agent.py')


def write_log(entry):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open('a', encoding='utf-8') as file:
            file.write(json.dumps(entry, ensure_ascii=False, default=str)[:6000] + '\n')
    except OSError:
        pass


def run_job(job):
    """Führt einen Auftrag mit denselben Prüfungen wie lokal aus (blockierend, läuft in einem Thread)."""
    from laptop_agent import local_action
    try:
        result = local_action(job)
    except Exception as error:
        result = {'error': str(error)[:200] if isinstance(error, ValueError) else 'PC-Aktion fehlgeschlagen.'}
    write_log({'time': time.strftime('%Y-%m-%d %H:%M:%S'), 'tool': job.get('tool'),
               'args': {k: str(v)[:200] for k, v in (job.get('args') or {}).items()},
               'approved': job.get('approved') is True, 'ok': not (isinstance(result, dict) and 'error' in result)})
    return result


async def session(config):
    import websockets
    import telemetry
    url = ws_url(config['server'])
    options = {'max_size': 8_000_000, 'open_timeout': 15, 'ping_interval': 20}
    if url.startswith('wss://'):
        options['ssl'] = tls_context()
    async with websockets.connect(url, **options) as socket:
        await socket.send(json.dumps({'type': 'auth', 'token': config['token']}))
        hello = json.loads(await asyncio.wait_for(socket.recv(), 15))
        if hello.get('type') != 'ready':
            raise PermissionError(hello.get('detail', 'Agent-Zugang verweigert.'))
        print('Verbunden mit JARVIS als „' + hello.get('name', 'PC') + '“. Strg+C beendet den Agent.', flush=True)
        queue = asyncio.Queue()
        send_lock = asyncio.Lock()

        async def send(payload):
            async with send_lock:
                await socket.send(json.dumps(payload, ensure_ascii=False, default=str))

        async def worker():
            while True:
                job = await queue.get()
                result = await asyncio.to_thread(run_job, job)
                await send({'type': 'result', 'id': job['id'], 'result': result})

        async def report():
            while True:
                data = await asyncio.to_thread(telemetry.snapshot)
                await send({'type': 'telemetry', 'data': {key: data.get(key) for key in TELEMETRY_FIELDS}})
                await asyncio.sleep(10)

        tasks = [asyncio.create_task(worker()), asyncio.create_task(report())]
        try:
            async for raw in socket:
                message = json.loads(raw)
                kind = message.get('type')
                if kind == 'job' and isinstance(message.get('id'), str):
                    if queue.qsize() >= 10:
                        await send({'type': 'result', 'id': message['id'], 'result': {'error': 'Agent ist ausgelastet.'}})
                    else:
                        queue.put_nowait(message)
                elif kind == 'stop':
                    dropped = 0
                    while not queue.empty():
                        job = queue.get_nowait()
                        dropped += 1
                        await send({'type': 'result', 'id': job['id'], 'result': {'error': 'Durch Stopp JARVIS verworfen.'}})
                    write_log({'time': time.strftime('%Y-%m-%d %H:%M:%S'), 'tool': 'emergency_stop', 'dropped': dropped})
                    print('Stopp JARVIS empfangen: ' + str(dropped) + ' wartende Aufträge verworfen.', flush=True)
        finally:
            for task in tasks:
                task.cancel()


async def run_forever():
    config = load_config()
    delay = 2
    while True:
        try:
            await session(config)
            delay = 2
        except PermissionError as error:
            raise SystemExit(str(error) + ' Gerät im Dashboard neu koppeln.')
        except (OSError, asyncio.TimeoutError, ValueError) as error:
            print('Server nicht erreichbar (' + type(error).__name__ + '). Neuer Versuch in ' + str(delay) + ' s …', flush=True)
        except Exception as error:
            if type(error).__name__ in ('ConnectionClosed', 'ConnectionClosedError', 'ConnectionClosedOK', 'InvalidStatus', 'InvalidHandshake'):
                print('Verbindung getrennt. Neuer Versuch in ' + str(delay) + ' s …', flush=True)
            else:
                raise
        await asyncio.sleep(delay)
        delay = min(delay * 2, 30)


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description='JARVIS Windows-Agent')
    parser.add_argument('--pair', metavar='CODE', nargs='?', const='', help='Kopplungscode aus dem Dashboard (ohne Wert: wird abgefragt)')
    parser.add_argument('--server', help='Adresse des JARVIS-Servers, z. B. https://dein-server.de')
    args = parser.parse_args()
    if os.name != 'nt':
        raise SystemExit('Der Windows-Agent läuft nur unter Windows.')
    if args.pair is not None:
        if not args.pair:
            args.pair = input('Kopplungscode aus dem Dashboard eingeben: ').strip()
        if not args.server:
            raise SystemExit('Bitte zusätzlich --server https://… angeben.')
        pair(args.pair, args.server)
        return
    try:
        asyncio.run(run_forever())
    except KeyboardInterrupt:
        print('Windows-Agent beendet.')


if __name__ == '__main__':
    main()
