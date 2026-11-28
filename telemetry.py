import os
import platform
import threading
import time
from pathlib import Path
import shutil
from functools import lru_cache
import subprocess
try:
    import psutil
except ImportError:
    psutil = None

START = time.monotonic()
lock = threading.RLock()
reports = {}
last_net = None
sensor_cache=(0,[])


@lru_cache(maxsize=1)
def processor_name():
    if os.name=='nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                return winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
        except OSError:pass
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.split(':',1)[0].strip() in ('model name','Hardware'):
                return line.split(':',1)[1].strip()
    except OSError:pass
    return platform.processor() or None


@lru_cache(maxsize=1)
def gpu_names():
    if os.name!='nt':return []
    try:
        import json
        response=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',
            '@(Get-CimInstance Win32_VideoController -ErrorAction Stop | Select-Object -ExpandProperty Name) | ConvertTo-Json -Compress'],
            capture_output=True,text=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW)
        data=json.loads(response.stdout) if response.returncode==0 else []
        return data if isinstance(data,list) else [data] if isinstance(data,str) else []
    except (OSError,ValueError,subprocess.TimeoutExpired):return []


def temperatures():
    global sensor_cache
    now=time.monotonic()
    if now-sensor_cache[0]<15:return sensor_cache[1]
    sensors=[]
    if psutil and hasattr(psutil,'sensors_temperatures'):
        try:
            sensors=[{'name':name+'/'+(value.label or 'Sensor'),'celsius':value.current}
                     for name,values in psutil.sensors_temperatures().items() for value in values if value.current is not None]
        except (OSError,NotImplementedError):pass
    if os.name=='nt' and not sensors:
        # Optional: report actual sensors if a hardware monitor exposes them.
        code="$items=@(); foreach ($ns in @('root/LibreHardwareMonitor','root/OpenHardwareMonitor')) { $items += @(Get-CimInstance -Namespace $ns -ClassName Sensor -ErrorAction SilentlyContinue | Where-Object SensorType -eq 'Temperature' | Select-Object Name,Value) }; ConvertTo-Json -InputObject @($items) -Compress"
        try:
            import json
            response=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',code],capture_output=True,text=True,timeout=4,creationflags=subprocess.CREATE_NO_WINDOW)
            data=json.loads(response.stdout) if response.stdout.strip() else []
            if isinstance(data,dict):data=[data]
            sensors=[{'name':row['Name'],'celsius':float(row['Value'])} for row in data if row.get('Value') is not None]
        except (OSError,ValueError,KeyError,subprocess.TimeoutExpired):pass
    sensor_cache=(now,sensors)
    return sensors


def extras():
    frequency=None
    if psutil:
        try:
            value=psutil.cpu_freq()
            frequency=value.current if value else None
        except (OSError,NotImplementedError):pass
    return {'processor':processor_name(),'architecture':platform.machine(),'os_version':platform.platform(),
            'physical_cores':psutil.cpu_count(logical=False) if psutil else None,
            'threads':os.cpu_count(),'cpu_frequency_mhz':frequency,'gpu_names':gpu_names()}


def snapshot():
    global last_net
    if psutil is None:
        return basic_snapshot()
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(os.path.abspath(os.sep))
    cpu = psutil.cpu_percent(interval=None)
    counters, now = psutil.net_io_counters(), time.monotonic()
    with lock:
        speed = None
        if last_net:
            old, timestamp = last_net
            speed = max(0, (counters.bytes_sent+counters.bytes_recv-old)/(now-timestamp))
        last_net = (counters.bytes_sent+counters.bytes_recv, now)
    sensors=temperatures()
    temperature=sensors[0]['celsius'] if sensors else None
    battery = psutil.sensors_battery()
    return {**extras(), 'status': 'online', 'source': 'server_host', 'hostname': platform.node(),
            'platform': platform.system(), 'cpu_percent': cpu, 'ram_percent': mem.percent,
            'ram_total_bytes': mem.total, 'ram_used_bytes': mem.used, 'ram_available_bytes':mem.available,'cores': psutil.cpu_count(),
            'disk_total_bytes':disk.total,'disk_free_bytes':disk.free,'temperature_sensors':sensors,
            'temperature_c': temperature, 'network_bytes_per_second': speed,
            'disk_percent': disk.percent, 'battery_percent': battery.percent if battery else None,
            'charging': battery.power_plugged if battery else None, 'uptime_seconds': now-START,
            'updated': time.time()}


def basic_snapshot():
    """Android-Fallback: keine erfundenen Werte bei gesperrtem /proc."""
    total = used = percent = None
    try:
        values = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            key, value = line.split(':', 1)
            values[key] = int(value.split()[0]) * 1024
        total = values.get('MemTotal')
        available = values.get('MemAvailable')
        if total and available is not None:
            used = total - available
            percent = used / total * 100
    except (OSError, ValueError, IndexError):
        pass
    disk = shutil.disk_usage(Path(__file__).resolve().parent)
    return {**extras(),'status':'online', 'source':'server_host', 'hostname':platform.node(),
            'platform':platform.system(), 'cpu_percent':None, 'ram_percent':percent,
            'ram_total_bytes':total, 'ram_used_bytes':used, 'cores':os.cpu_count(),
            'disk_total_bytes':disk.total,'disk_free_bytes':disk.free,'temperature_sensors':[],
            'temperature_c':None, 'network_bytes_per_second':None,
            'disk_percent':disk.used/disk.total*100, 'battery_percent':None,
            'charging':None, 'uptime_seconds':time.monotonic()-START, 'updated':time.time(),
            'note':'Basis-Telemetrie ohne psutil; Android kann Systemwerte sperren.'}


def receive(device_id, values):
    with lock:
        reports[device_id] = {**values, 'status': 'online', 'source': 'device_report', 'updated': time.time()}


def all_devices():
    server = snapshot()
    result = {'server': server}
    with lock:
        for name in ('pc', 'iphone'):
            report = reports.get(name)
            if report and time.time()-report['updated'] < 90:
                result[name] = dict(report)
            elif name == 'pc' and platform.system() == 'Windows' and not report:
                result[name] = {**server, 'source': 'same_host_as_server'}
            else:
                result[name] = {'status': 'offline', 'source': 'no_recent_report',
                                'note': 'Keine aktuelle Gerätemeldung.'}
    return result


def device_info(device_id='pc'):
    if device_id not in ('pc','server','iphone'):raise ValueError('Gerät muss pc, server oder iphone sein.')
    return {'device_id':device_id,**all_devices()[device_id]}
