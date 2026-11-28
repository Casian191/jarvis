"""Kurzer Telefonstatus zwischen Agent und Dashboard, ohne Gesprächsinhalte."""
import json
import os
from pathlib import Path
import tempfile
import time

PATH=Path(__file__).resolve().parent/'data'/'phone_status.json'
STATES={'starting','registering','registered','ringing','connected','speaking','listening','processing','sleeping','offline','error'}


def write(state):
    if state not in STATES:raise ValueError('Ungültiger Telefonstatus.')
    PATH.parent.mkdir(exist_ok=True)
    fd,name=tempfile.mkstemp(dir=PATH.parent,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as file:
            json.dump({'state':state,'updated':time.time(),'pid':os.getpid()},file)
        os.replace(name,PATH)
    finally:
        if os.path.exists(name):os.unlink(name)


def read():
    try:
        value=json.loads(PATH.read_text(encoding='utf-8'))
        if value.get('state') not in STATES or time.time()-value.get('updated',0)>10:
            return {'state':'offline','online':False}
        return {'state':value['state'],'online':value['state'] not in ('offline','error'),'pid':value.get('pid')}
    except (OSError,ValueError,TypeError):
        return {'state':'offline','online':False}
