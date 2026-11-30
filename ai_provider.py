"""Austauschbarer API-Anbieter; Schlüssel bleiben im Backend."""
import os
import json
from pathlib import Path
import tempfile
import threading

CHOICE=Path(__file__).resolve().parent/'data'/'ai_choice.json'
choice_lock=threading.RLock()


def current_provider():
    try:
        provider=json.loads(CHOICE.read_text(encoding='utf-8'))['provider']
        if provider in ('openai','groq'):return provider
    except (OSError,ValueError,KeyError,TypeError):pass
    # Groq ist der Standard; OpenAI bleibt optional.
    return os.environ.get('JARVIS_AI_PROVIDER','groq').casefold()


def select(provider):
    if provider not in ('openai','groq'):raise ValueError('Unbekannter KI-Anbieter.')
    key='OPENAI_API_KEY' if provider=='openai' else 'GROQ_API_KEY'
    if not os.environ.get(key):raise ValueError(key+' fehlt in .env. Schlüssel eintragen und JARVIS neu starten.')
    with choice_lock:
        CHOICE.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=CHOICE.parent,suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as file:json.dump({'provider':provider},file)
            os.replace(name,CHOICE)
        finally:
            if os.path.exists(name):os.unlink(name)
    return summary()


def summary():
    ai=settings()
    return {'selected':ai['provider'],'name':ai['name'],'model':ai['chat'],
            'available':{'openai':bool(os.environ.get('OPENAI_API_KEY')),'groq':bool(os.environ.get('GROQ_API_KEY'))}}


def settings():
    provider=current_provider()
    if provider=='openai':
        return {'name':'OpenAI','provider':provider,'base':'https://api.openai.com/v1',
                'key':os.environ.get('OPENAI_API_KEY',''),'key_var':'OPENAI_API_KEY',
                'chat':os.environ.get('OPENAI_MODEL','gpt-5.4'),
                'transcribe':os.environ.get('OPENAI_STT_MODEL','gpt-4o-mini-transcribe'),
                'vision':os.environ.get('OPENAI_VISION_MODEL','gpt-4.1-mini')}
    if provider=='groq':
        return {'name':'Groq','provider':provider,'base':'https://api.groq.com/openai/v1',
                'key':os.environ.get('GROQ_API_KEY',''),'key_var':'GROQ_API_KEY',
                'chat':os.environ.get('GROQ_MODEL','openai/gpt-oss-20b'),
                'transcribe':os.environ.get('GROQ_STT_MODEL','whisper-large-v3-turbo'),
                'transcribe_fallbacks':['whisper-large-v3-turbo','whisper-large-v3'],
                'vision':os.environ.get('GROQ_VISION_MODEL','qwen/qwen3.8-27b')}
    raise ValueError('JARVIS_AI_PROVIDER muss openai oder groq sein.')


def chat_payload(messages,tools,ai=None):
    ai=ai or settings()
    payload={'model':ai['chat'],'messages':messages,'tools':tools}
    if ai['provider']=='openai':
        payload['max_completion_tokens']=6000
        if ai['chat'].startswith(('gpt-5','gpt-6','o1','o3','o4')):
            payload['reasoning_effort']=os.environ.get('OPENAI_REASONING_EFFORT','medium')
        else:payload['temperature']=.2
    else:
        # Keep every capability, but avoid resending verbose catalog descriptions.
        import copy
        compact = copy.deepcopy(tools)
        for tool in compact:
            function = tool.get('function', {})
            description = function.get('description', '')
            function['description'] = description.split('. ')[0][:180]
        payload['tools'] = compact
        payload.update(max_tokens=600,temperature=.2)
    return payload


def error_message(response,name,operation):
    try:
        error=response.json().get('error',{})
        code=error.get('code','') if isinstance(error,dict) else ''
        kind=error.get('type','') if isinstance(error,dict) else ''
    except (ValueError,AttributeError):
        code=kind=''
        error={}
    if response.status_code==429:
        if code in ('insufficient_quota','credit_balance_exhausted') or kind=='insufficient_quota':
            return name+': API-Guthaben oder Kontingent aufgebraucht, Sir. Abrechnung prüfen oder einen anderen Anbieter im Dashboard wählen.'
        message = error.get('message', '') if isinstance(error, dict) else ''
        lower = message.casefold()
        category = 'Tokenlimit' if 'token' in lower else 'Audiolimit' if any(word in lower for word in ('audio', 'seconds')) else 'Anfragelimit'
        period = ' pro Tag' if any(word in lower for word in ('per day', 'daily', 'tpd', 'rpd')) else ' pro Minute' if any(word in lower for word in ('per minute', 'tpm', 'rpm')) else ''
        retry = response.headers.get('retry-after', '')
        wait = (' Erneut versuchen nach '+retry+' Sekunden.') if retry.isdigit() else ' Bitte später erneut versuchen.'
        return name+': '+category+period+' vom API-Anbieter gemeldet (HTTP 429), Sir.'+wait
    if response.status_code==403 and 'blocked' in str(code):
        return (name+': Das Modell ist in den Groq-Projekteinstellungen gesperrt, Sir. Unter '
                'console.groq.com/settings/project/limits freischalten (z. B. whisper-large-v3-turbo).')
    if response.status_code==401:return name+': API-Key wurde abgelehnt, Sir. Schlüssel in .env prüfen und JARVIS neu starten.'
    return name+': '+operation+' fehlgeschlagen (HTTP '+str(response.status_code)+'), Sir.'
