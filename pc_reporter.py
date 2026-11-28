"""Auf dem Windows-PC starten, wenn JARVIS auf einem anderen Server läuft."""
import os
import time
from urllib.parse import urlparse
import httpx
import telemetry


def run():
    url = os.environ.get('JARVIS_REPORT_URL', '')
    token = os.environ.get('JARVIS_PC_REPORT_TOKEN', '')
    if urlparse(url).scheme != 'https' or not token:
        raise SystemExit('JARVIS_REPORT_URL (HTTPS) und JARVIS_PC_REPORT_TOKEN setzen.')
    with httpx.Client(timeout=10) as client:
        while True:
            data = telemetry.snapshot()
            payload = {key:data.get(key) for key in ('cpu_percent','ram_percent','battery_percent','charging','cores','temperature_c','network_bytes_per_second')}
            try:
                response = client.post(url.rstrip('/')+'/api/telemetry/report', json={'device_id':'pc',**payload}, headers={'Authorization':'Bearer '+token})
                print('Gerätewerte übermittelt.' if response.is_success else f'Gerätemeldung fehlgeschlagen: HTTP {response.status_code}')
            except httpx.HTTPError:
                print('Server nicht erreichbar; erneuter Versuch in 15 Sekunden.')
            time.sleep(15)


if __name__ == '__main__':
    try:
        run()
    except KeyboardInterrupt:
        pass
