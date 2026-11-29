"""Aufträge für den Heim-PC. Der PC verbindet sich ausgehend: per WebSocket (windows_agent.py)
oder per Abfrage (älterer laptop_agent.py). Am PC muss kein Port geöffnet werden."""
import threading
import time
import uuid

PC_TOOLS={'open_camera','list_apps','open_app','open_url','search_web','device_info','list_windows','window_action',
          'screen_info','pc_click','pc_type_text','pc_media','list_dir','read_file','write_file',
          'edit_file','check_python','shutdown_pc','cancel_shutdown','capture_screen','list_allowed_folders',
          'internet_call_owner','project_overview','project_find_errors','search_code','git_status','git_diff',
          'git_log','git_commit','run_tests','create_folder','move_path'}
# Werkzeuge, die länger als üblich dauern dürfen (Sekunden)
TOOL_TIMEOUTS={'run_tests':300,'project_find_errors':60,'project_overview':30,'search_code':30,'git_commit':30}
lock=threading.RLock()
jobs={}
last_seen=0.0
_sender=None      # Funktion, die einen Auftrag an den verbundenen WebSocket-Agent schickt
_identity=None    # Geräte-ID des verbundenen Agents


def attach(sender, identity=None):
    """Der WebSocket-Agent ist verbunden. Ein neuer Agent ersetzt einen alten."""
    global _sender,_identity
    with lock:
        _sender,_identity=sender,identity


def detach(sender):
    global _sender,_identity
    with lock:
        if _sender is sender:
            _sender,_identity=None,None


def agent_identity():
    return _identity


def online():
    return _sender is not None or time.monotonic()-last_seen<20


def dispatch(tool,args,approved=False,timeout=None):
    timeout=timeout or TOOL_TIMEOUTS.get(tool,30)
    if tool not in PC_TOOLS:
        raise ValueError('Tool ist nicht für den PC-Agent freigegeben.')
    with lock:
        if not online():
            raise ValueError('PC-Agent ist offline. Auf dem PC windows_agent.py starten oder den PC einschalten.')
        if len(jobs)>=10:
            raise ValueError('PC-Auftragslimit erreicht.')
        key=uuid.uuid4().hex
        job={'id':key,'tool':tool,'args':dict(args),'approved':approved,'expires':time.monotonic()+timeout,
             'state':'queued','event':threading.Event(),'result':None}
        jobs[key]=job
        sender=_sender
        if sender is not None:
            job['state']='running'
    try:
        if sender is not None:
            try:
                sender({'type':'job','id':key,'tool':tool,'args':dict(args),'approved':approved})
            except Exception:
                raise ValueError('PC-Agent ist nicht erreichbar.')
        if not job['event'].wait(timeout):
            raise ValueError('PC-Zeitlimit erreicht. Eine schon gestartete Aktion könnte noch laufen; nicht automatisch wiederholen.')
        return job['result']
    finally:
        with lock:
            jobs.pop(key,None)


def poll():
    global last_seen
    with lock:
        last_seen=time.monotonic()
        for job in jobs.values():
            if job['state']=='queued' and job['expires']>time.monotonic():
                job['state']='running'
                return {key:job[key] for key in ('id','tool','args','approved')}
    return None


def finish(key,result):
    with lock:
        job=jobs.get(key)
        if not job or job['state']!='running':
            return False
        job['result']=result
        job['state']='finished'
        job['event'].set()
        return True


def cancel_all(reason='Abgebrochen.'):
    """Not-Aus: alle offenen Aufträge sofort beenden und den Agent informieren."""
    with lock:
        count=0
        for job in jobs.values():
            if job['state'] in ('queued','running'):
                job['result']={'error':reason}
                job['state']='finished'
                job['event'].set()
                count+=1
        sender=_sender
    if sender is not None:
        try:
            sender({'type':'stop','reason':reason})
        except Exception:
            pass
    return count
