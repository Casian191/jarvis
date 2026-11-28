"""Laptop-Agent holt Aufträge vom Server: keine offenen Ports am Laptop."""
import threading
import time
import uuid

PC_TOOLS={'open_camera','list_apps','open_app','open_url','search_web','device_info','list_windows','window_action',
          'screen_info','pc_click','pc_type_text','pc_media','list_dir','read_file','write_file',
          'edit_file','check_python','shutdown_pc','cancel_shutdown','capture_screen'}
lock=threading.RLock()
jobs={}
last_seen=0.0


def online():
    return time.monotonic()-last_seen<20


def dispatch(tool,args,approved=False):
    if tool not in PC_TOOLS:
        raise ValueError('Tool ist nicht für den Laptop freigegeben.')
    with lock:
        if not online():
            raise ValueError('Laptop-Agent ist offline. laptop_agent.py auf dem Laptop starten.')
        if len(jobs)>=10:
            raise ValueError('Laptop-Auftragslimit erreicht.')
        key=uuid.uuid4().hex
        job={'id':key,'tool':tool,'args':dict(args),'approved':approved,'expires':time.monotonic()+30,
             'state':'queued','event':threading.Event(),'result':None}
        jobs[key]=job
    try:
        if not job['event'].wait(30):
            raise ValueError('Laptop-Zeitlimit erreicht. Eine schon gestartete Aktion könnte noch laufen; nicht automatisch wiederholen.')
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
