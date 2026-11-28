"""Auf Windows starten; verbindet sich ausgehend zum Android-JARVIS."""
import base64
import os
import time
from urllib.parse import urlparse
import httpx
import main
import remote_pc
import telemetry
import windows_capture


def local_action(job):
    name,args=job.get('tool'),job.get('args')
    if name not in remote_pc.PC_TOOLS or not isinstance(args,dict):
        raise ValueError('Unzulässiger Laptop-Auftrag.')
    if name=='capture_screen':
        if not job.get('approved') or args:
            raise ValueError('Bildschirmfreigabe fehlt.')
        image,size=windows_capture.capture()
        return {'image':base64.b64encode(image).decode('ascii'),'size':list(size)}
    return main.execute(name,args,'',approved=job.get('approved') is True,local=True)


def run():
    if os.name!='nt':
        raise SystemExit('Dieser Agent ist für Windows eingerichtet.')
    url=os.environ.get('JARVIS_SERVER_URL','').rstrip('/')
    parsed=urlparse(url)
    if parsed.scheme!='https' and not (parsed.scheme=='http' and parsed.hostname in ('localhost','127.0.0.1')):
        raise SystemExit('JARVIS_SERVER_URL auf die HTTPS-Adresse des Android-Servers setzen.')
    token=os.environ.get('JARVIS_LAPTOP_TOKEN','')
    if not token:
        raise SystemExit('JARVIS_LAPTOP_TOKEN fehlt.')
    verify=os.environ.get('JARVIS_SERVER_CA') or True
    print('Laptop-Agent aktiv. Strg+C beendet die PC-Verbindung.')
    with httpx.Client(base_url=url,headers={'Authorization':'Bearer '+token},verify=verify,timeout=12) as client:
        count=0
        while True:
            try:
                response=client.get('/api/laptop/poll')
                if response.status_code==401:
                    raise SystemExit('Laptop-Zugangsschlüssel stimmt nicht mit dem Server überein.')
                response.raise_for_status()
                job=response.json().get('job')
                if job:
                    try:
                        result=local_action(job)
                    except Exception as error:
                        result={'error':str(error)[:200] if isinstance(error,ValueError) else 'Laptop-Aktion fehlgeschlagen.'}
                    # Never repeat an action when delivering its result fails.
                    client.post('/api/laptop/result',json={'id':job['id'],'result':result}).raise_for_status()
                if count%5==0:
                    data=telemetry.snapshot()
                    fields=('cpu_percent','ram_percent','battery_percent','charging','cores','temperature_c','network_bytes_per_second',
                            'processor','architecture','os_version','physical_cores','threads','cpu_frequency_mhz',
                            'ram_total_bytes','ram_used_bytes','ram_available_bytes','disk_total_bytes','disk_free_bytes','gpu_names','temperature_sensors')
                    client.post('/api/laptop/telemetry',json={key:data.get(key) for key in fields}).raise_for_status()
                count+=1
            except httpx.HTTPError:
                print('Android-Verbindung unterbrochen; erneuter Versuch folgt.')
            time.sleep(2)


if __name__=='__main__':
    try:
        run()
    except KeyboardInterrupt:
        print('Laptop-Agent beendet.')
