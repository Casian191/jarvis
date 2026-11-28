"""Linphone-SDK: eigener Anrufer, automatische Audioannahme, Conrad im RTP-Anruf.

Läuft auf dem Windows-PC (braucht die Linphone-App/SDK). Zwei Betriebsarten:
- lokal:   JARVIS läuft auf demselben PC (Standard, wie bisher)
- Server:  einmal koppeln, dann gehen Spracherkennung und Antworten über den Root-Server:
           python linphone_jarvis.py --pair CODE --server https://dein-server.de
           (Code im Dashboard erzeugen: Typ „iPhone“, Rechte „Benutzen“)
Im Anruf: „Stopp JARVIS“ bricht alle Aufträge ab, „Auflegen“ beendet das Gespräch.
"""
import argparse
import asyncio
import configparser
import ctypes as C
import io
import json
import math
import os
from pathlib import Path
import re
import struct
import tempfile
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor

import httpx
import sleep_mode
import speech_output
import phone_status

P=C.c_void_p; S=C.c_char_p; I=C.c_int
ROOT=Path(__file__).resolve().parent
PHONE_CONFIG=ROOT/'data'/'phone.json'
HANGUP={'auflegen','anruf beenden','gespräch beenden','jarvis auflegen','leg auf'}


def backend():
    """Ziel für Spracherkennung und Antworten: gekoppelter Server oder das lokale JARVIS im selben Prozess."""
    if PHONE_CONFIG.exists():
        data=json.loads(PHONE_CONFIG.read_text(encoding='utf-8'))
        return {'base':data['server'],'token':data['token'],'transport':None,'remote':True}
    url=os.environ.get('JARVIS_PHONE_BACKEND_URL','')
    if url and url!='http://127.0.0.1:8000':
        raise RuntimeError('Für einen entfernten Server den Telefon-Agent koppeln (--pair CODE --server …).')
    import main
    return {'base':url or 'http://localhost','token':main.TOKEN,
            'transport':None if url else httpx.ASGITransport(app=main.app),'remote':False}


def pair(code,server):
    from windows_agent import base_url
    url=base_url(server)
    response=httpx.post(url+'/api/devices/pair',json={'code':code},timeout=15,verify=os.environ.get('JARVIS_SERVER_CA') or True)
    data=response.json() if response.headers.get('content-type','').startswith('application/json') else {}
    if response.status_code!=200:raise SystemExit('Kopplung fehlgeschlagen: '+str(data.get('detail',response.status_code)))
    if data.get('role')!='device':raise SystemExit('Im Dashboard Rechte „Benutzen“ wählen (kein Agent, nicht nur ansehen).')
    PHONE_CONFIG.parent.mkdir(parents=True,exist_ok=True)
    PHONE_CONFIG.write_text(json.dumps({'server':url,'token':data['token'],'device_id':data['device_id']}),encoding='utf-8')
    print('Telefon-Agent gekoppelt als „'+data['name']+'“. Start mit: python linphone_jarvis.py --ask-password')


class StatusReporter:
    """Meldet dem Root-Server alle 3 Sekunden den Telefonstatus (nur den Status, keine Gesprächsinhalte)."""
    def __init__(self,target):
        self.target,self.state,self.running=target,'starting',True
        if target['remote']:threading.Thread(target=self._loop,daemon=True).start()

    def _loop(self):
        with httpx.Client(base_url=self.target['base'],headers={'Authorization':'Bearer '+self.target['token']},timeout=5,
                          verify=os.environ.get('JARVIS_SERVER_CA') or True) as client:
            while self.running:
                try:client.post('/api/phone/status',json={'state':self.state})
                except httpx.HTTPError:pass
                time.sleep(3)

    def close(self):
        self.state='offline';self.running=False
        if self.target['remote']:
            try:httpx.post(self.target['base']+'/api/phone/status',json={'state':'offline'},timeout=3,
                           headers={'Authorization':'Bearer '+self.target['token']},verify=os.environ.get('JARVIS_SERVER_CA') or True)
            except httpx.HTTPError:pass


def caller_allowed(user,domain,target):
    match=re.fullmatch(r'sips?:([^@;\s]+)@([^;\s]+)',target)
    return bool(match and user==match[1] and domain.casefold()==match[2].casefold())


def pcm_header(path):
    """Findet Daten auch in einer noch laufend geschriebenen WAV-Aufnahme."""
    with path.open('rb') as file:
        if file.read(4)!=b'RIFF':return None
        file.read(4)
        if file.read(4)!=b'WAVE':return None
        fmt=None
        for _ in range(20):
            chunk=file.read(8)
            if len(chunk)!=8:return None
            name,size=struct.unpack('<4sI',chunk)
            if name==b'fmt ':
                data=file.read(min(size,128))
                if len(data)<16:return None
                kind,channels,rate,_,_,bits=struct.unpack('<HHIIHH',data[:16])
                if kind!=1 or bits!=16:raise ValueError('Linphone-Aufnahme ist nicht PCM16.')
                fmt=(channels,rate)
                if size>128:file.seek(size-128,1)
            elif name==b'data':
                return (file.tell(),*fmt) if fmt else None
            else:file.seek(size,1)
            if size%2:file.seek(1,1)
    return None


class SDK:
    def __init__(self,folder):
        self.folder=Path(folder)
        os.environ['SOCI_BACKENDS_PATH']=str(self.folder/'bin')
        os.environ['PATH']=str(self.folder/'bin')+os.pathsep+os.environ.get('PATH','')
        self.dll_path=os.add_dll_directory(str(self.folder/'bin'))
        self.sqlite_backend=C.CDLL(str(self.folder/'bin'/'soci_sqlite3_4_0.dll'))
        self.lib=C.CDLL(str(self.folder/'bin'/'liblinphone.dll'))
        specs={
            'linphone_core_get_version':(S,[]),'linphone_factory_get':(P,[]),
            'linphone_logging_service_get':(P,[]),'linphone_logging_service_set_log_level_mask':(None,[P,C.c_uint]),
            'linphone_factory_create_config_from_string':(P,[P,S]),'linphone_config_unref':(None,[P]),
            'linphone_factory_create_core_with_config_3':(P,[P,P,P]),
            'linphone_factory_set_top_resources_dir':(None,[P,S]),
            'linphone_factory_set_data_resources_dir':(None,[P,S]),
            'linphone_factory_set_sound_resources_dir':(None,[P,S]),
            'linphone_factory_set_data_dir':(None,[P,S]),'linphone_factory_set_config_dir':(None,[P,S]),
            'linphone_factory_set_cache_dir':(None,[P,S]),
            'linphone_factory_create_core_cbs':(P,[P]),'linphone_core_add_callbacks':(None,[P,P]),
            'linphone_core_cbs_unref':(None,[P]),'linphone_core_start':(I,[P]),
            'linphone_core_stop':(None,[P]),'linphone_core_unref':(None,[P]),'linphone_core_iterate':(None,[P]),
            'linphone_core_set_use_files':(None,[P,I]),'linphone_core_get_use_files':(I,[P]),
            'linphone_core_set_record_file':(None,[P,S]),'linphone_core_set_play_file':(None,[P,S]),
            'linphone_core_set_ring':(None,[P,S]),'linphone_core_set_ringback':(None,[P,S]),
            'linphone_core_enable_video_capture':(None,[P,I]),'linphone_core_enable_video_display':(None,[P,I]),
            'linphone_core_set_max_calls':(None,[P,I]),'linphone_core_create_call_params':(P,[P,P]),
            'linphone_call_params_enable_video':(None,[P,I]),'linphone_call_params_unref':(None,[P]),
            'linphone_call_params_set_record_file':(None,[P,S]),
            'linphone_call_start_recording':(None,[P]),'linphone_call_stop_recording':(None,[P]),
            'linphone_call_accept_with_params':(I,[P,P]),'linphone_call_terminate':(I,[P]),
            'linphone_call_ref':(P,[P]),'linphone_call_unref':(None,[P]),'linphone_call_get_state':(I,[P]),
            'linphone_call_get_remote_address':(P,[P]),'linphone_address_get_username':(S,[P]),
            'linphone_address_get_domain':(S,[P]),'linphone_call_get_player':(P,[P]),
            'linphone_player_open':(I,[P,S]),'linphone_player_start':(I,[P]),
            'linphone_player_get_state':(I,[P]),'linphone_player_close':(None,[P]),
            'linphone_core_get_default_proxy_config':(P,[P]),'linphone_proxy_config_get_state':(I,[P])}
        specs.update({'linphone_proxy_config_get_error_info':(P,[P]),
                      'linphone_error_info_get_protocol_code':(I,[P]),'linphone_error_info_get_phrase':(S,[P]),
                      'linphone_auth_info_new':(P,[S,S,S,S,S,S]),'linphone_auth_info_unref':(None,[P]),
                      'linphone_core_add_auth_info':(None,[P,P])})
        for name,(result,args) in specs.items():
            function=getattr(self.lib,name);function.restype=result;function.argtypes=args
        self.callback_type=C.CFUNCTYPE(None,P,P,I,S)
        function=self.lib.linphone_core_cbs_set_call_state_changed
        function.restype=None;function.argtypes=[P,self.callback_type]
        self.lib.linphone_logging_service_set_log_level_mask(self.lib.linphone_logging_service_get(),0)


def make_config(path,temporary,identity,resources=None,password=None):
    original=configparser.ConfigParser(interpolation=None,strict=False)
    original.read(path,encoding='utf-8')
    result=configparser.ConfigParser(interpolation=None)
    for section in original.sections():
        if re.fullmatch(r'auth_info_\d+|proxy_\d+|nat_policy_\d+|audio_codec_\d+',section) or section in ('sip','net','rtp','proxy_default_values','default_nat_policy_values'):
            result[section]=dict(original.items(section))
    if not any(identity in values.get('reg_identity','') for section,values in result.items() if section.startswith('proxy_')):
        raise ValueError('JARVIS-Konto ist in der Linphone-PC-App noch nicht angemeldet.')
    if password:
        for section in list(result.sections()):
            if section.startswith('auth_info_'):result.remove_section(section)
        # Plain credentials are passed through the SDK, never serialized into INI.
    if not result.has_section('misc'):result.add_section('misc')
    result['misc']['data_path']=str(temporary)
    result['misc']['history_max_size']='0'
    result['misc']['max_calls']='1'
    result['sound']={'use_files':'1','local_ring':'','remote_ring':''}
    result['video']={'capture':'0','display':'0'}
    if not result.has_section('sip'):result.add_section('sip')
    result['sip']['sip_port']='-1'
    result['sip']['sip_tcp_port']='-1'
    result['sip']['sip_tls_port']='-1'
    if resources:
        if not result.has_section('net'):result.add_section('net')
        result['net']['root_ca']=str(Path(resources)/'rootca.pem')
    buffer=io.StringIO();result.write(buffer)
    return buffer.getvalue()


class PhoneBot:
    def __init__(self,sdk,config_path,temporary,password=None):
        self.api=sdk.lib;self.sdk=sdk;self.temp=Path(temporary)
        self.target=os.environ.get('JARVIS_SIP_TARGET','')
        self.active=None;self.player=None;self.future=None;self.ready=False;self.sleeping=False
        self.playback_until=0;self.listening_since=0;self.received_bytes=0;self.audio_notice=False
        self.threshold=float(os.environ.get('JARVIS_PHONE_THRESHOLD','180'))
        self.phone_state='registering';self.last_status=0
        self.session='linphone-'+str(time.time_ns());self.cursor=0;self.frames=bytearray();self.voiced=0;self.last_voice=0
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.server=backend()
        self.reporter=StatusReporter(self.server)
        self.record=self.temp/'incoming.wav'
        factory=self.api.linphone_factory_get()
        self.api.linphone_factory_set_data_dir(factory,str(self.temp).encode())
        self.api.linphone_factory_set_config_dir(factory,str(self.temp).encode())
        self.api.linphone_factory_set_cache_dir(factory,str(self.temp).encode())
        self.api.linphone_factory_set_top_resources_dir(factory,str(sdk.folder/'share').encode())
        self.api.linphone_factory_set_data_resources_dir(factory,str(sdk.folder/'share'/'linphone').encode())
        self.api.linphone_factory_set_sound_resources_dir(factory,str(sdk.folder/'share'/'sounds').encode())
        text=make_config(config_path,self.temp,os.environ.get('JARVIS_SIP_IDENTITY',''),sdk.folder/'share'/'linphone',password)
        configuration=self.api.linphone_factory_create_config_from_string(factory,text.encode())
        self.core=self.api.linphone_factory_create_core_with_config_3(factory,configuration,None)
        self.api.linphone_config_unref(configuration)
        if not self.core:raise RuntimeError('Linphone-Core konnte nicht erstellt werden.')
        if password:
            identity=os.environ.get('JARVIS_SIP_IDENTITY','')
            match=re.fullmatch(r'sips?:([^@\s]+)@([^\s]+)',identity)
            if not match:raise ValueError('Ungültige JARVIS-SIP-Identität.')
            auth=self.api.linphone_auth_info_new(match[1].encode(),None,password.encode(),None,None,match[2].encode())
            if not auth:raise RuntimeError('SDK konnte die Zugangsdaten nicht anlegen.')
            self.api.linphone_core_add_auth_info(self.core,auth)
            self.api.linphone_auth_info_unref(auth)
        self.api.linphone_core_set_use_files(self.core,1)
        self.api.linphone_core_set_ring(self.core,None);self.api.linphone_core_set_ringback(self.core,None)
        self.api.linphone_core_enable_video_capture(self.core,0);self.api.linphone_core_enable_video_display(self.core,0)
        self.api.linphone_core_set_max_calls(self.core,1)
        self.callback=sdk.callback_type(self.on_call)
        self.callbacks=self.api.linphone_factory_create_core_cbs(factory)
        self.api.linphone_core_cbs_set_call_state_changed(self.callbacks,self.callback)
        self.api.linphone_core_add_callbacks(self.core,self.callbacks)

    def on_call(self,core,call,state,message):
        stage='Anruferprüfung'
        try:
            if state==1:
                address=self.api.linphone_call_get_remote_address(call)
                user=(self.api.linphone_address_get_username(address) or b'').decode()
                domain=(self.api.linphone_address_get_domain(address) or b'').decode()
                if self.active or not caller_allowed(user,domain,self.target):
                    self.api.linphone_call_terminate(call);return
                self.phone_state='ringing'
                self.active=self.api.linphone_call_ref(call);self.ready=False
                stage='Aufnahmestatus vorbereiten'
                self.cursor=0;self.reset_frames()
                stage='Anrufparameter erstellen'
                params=self.api.linphone_core_create_call_params(core,call)
                if not params:raise RuntimeError('Keine Anrufparameter erhalten.')
                stage='Video deaktivieren'
                self.api.linphone_call_params_enable_video(params,0)
                stage='Telefonaufnahme einrichten'
                self.api.linphone_call_params_set_record_file(params,str(self.record).encode())
                stage='SDK-Anrufannahme'
                code=self.api.linphone_call_accept_with_params(call,params)
                self.api.linphone_call_params_unref(params)
                if code:raise RuntimeError('SDK-Rückgabecode '+str(code))
                print('Eigenen iPhone-Anruf angenommen.',flush=True)
            elif call==self.active and state==8 and not self.ready:
                stage='Telefonaufnahme starten'
                self.api.linphone_call_start_recording(call)
                self.ready=True;self.sleeping=False
                self.phone_state='connected'
                print('Telefon-Audiostream bereit. Conrad wird vorbereitet.',flush=True)
                self.future=self.pool.submit(self.make_audio,'Ich bin da, Sir. Ich höre zu.')
            elif call==self.active and state in (13,14,19):
                self.ready=False
        except Exception as error:
            safe=str(error) if isinstance(error,RuntimeError) else type(error).__name__
            print('Linphone-Annahme fehlgeschlagen bei '+stage+': '+safe,flush=True)
            self.api.linphone_call_terminate(call)

    def reset_frames(self):
        self.frames.clear();self.voiced=0;self.last_voice=0

    def make_audio(self,text):
        import soundfile
        audio=asyncio.run(speech_output.synthesize(text))
        samples,rate=soundfile.read(io.BytesIO(audio),dtype='int16',always_2d=True)
        path=self.temp/('reply-'+str(time.time_ns())+'.wav')
        soundfile.write(str(path),samples,rate,subtype='PCM_16')
        return ('audio',path)

    async def api_turn(self,audio):
        target=self.server
        async with httpx.AsyncClient(transport=target['transport'],base_url=target['base'],headers={'Authorization':'Bearer '+target['token']},
                                     timeout=120,verify=os.environ.get('JARVIS_SERVER_CA') or True) as client:
            response=await client.post('/api/transcribe',content=audio,headers={'Content-Type':'audio/wav'})
            if response.status_code!=200:raise RuntimeError('Spracherkennung fehlgeschlagen (HTTP '+str(response.status_code)+').')
            text=response.json()['text'].strip()
            if not text:
                print('Keine Sprache im Telefonabschnitt erkannt.',flush=True)
                return None
            print('Telefonsprache erkannt; JARVIS verarbeitet die Anfrage.',flush=True)
            if sleep_mode.normalize(text) in HANGUP:return ('hangup',None)
            if sleep_mode.is_stop(text):
                stopped=await client.post('/api/stop')
                return 'Alles gestoppt, Sir.' if stopped.status_code==200 else 'Der Not-Aus hat nicht geantwortet, Sir.'
            mode=sleep_mode.command(text)
            if mode=='sleep':self.sleeping=True;return 'Sehr wohl, Sir. Ich warte auf Aufwachen, JARVIS.'
            if mode=='wake':self.sleeping=False;return 'Ich bin da, Sir.'
            if self.sleeping:return None
            answer=await client.post('/api/chat',json={'text':text,'session':self.session,'spoken':True,'input_device':'iphone','output_device':'iphone'})
            if answer.status_code!=200:raise RuntimeError('JARVIS-Anfrage fehlgeschlagen (HTTP '+str(answer.status_code)+').')
            if answer.json().get('waiting_for_finish'):
                print('Sprachabschnitt gespeichert. Warte auf das Wort fertig.',flush=True)
            return answer.json()['answer']

    def process(self,audio):
        result=asyncio.run(self.api_turn(audio))
        if isinstance(result,tuple):return result
        return self.make_audio(result) if result else ('silent',None)

    def poll_audio(self):
        if not self.record.exists():
            if self.listening_since and not self.audio_notice and time.monotonic()-self.listening_since>6:
                print('Linphone hat keine Aufnahmedatei angelegt. Telefonaufnahme ist noch nicht verfügbar.',flush=True)
                self.audio_notice=True
            return
        if self.player or self.future:
            self.cursor=self.record.stat().st_size;self.reset_frames();return
        header=pcm_header(self.record)
        if not header:return
        offset,channels,rate=header
        self.cursor=max(self.cursor,offset)
        size=self.record.stat().st_size
        count=min(size-self.cursor,rate*channels*2*2)
        count-=count%(channels*2)
        if count<=0:
            self.finish_speech(channels,rate)
            if self.listening_since and not self.audio_notice and time.monotonic()-self.listening_since>6:
                print('Noch keine neuen Telefon-Audiodaten. Mikrofonfreigabe und Stummschaltung in iPhone-Linphone prüfen.',flush=True)
                self.audio_notice=True
            return
        with self.record.open('rb') as file:file.seek(self.cursor);data=file.read(count)
        self.cursor+=len(data)
        self.received_bytes+=len(data)
        samples=struct.unpack('<'+'h'*(len(data)//2),data)
        rms=math.sqrt(sum(s*s for s in samples)/len(samples))
        if rms>self.threshold:
            self.voiced+=len(data)/(rate*channels*2);self.last_voice=time.monotonic()
        if self.voiced:self.frames.extend(data)
        self.finish_speech(channels,rate)

    def finish_speech(self,channels,rate):
        if self.voiced>=.3 and (time.monotonic()-self.last_voice>1.4 or len(self.frames)>rate*channels*2*20):
            buffer=io.BytesIO()
            with wave.open(buffer,'wb') as wav:
                wav.setnchannels(channels);wav.setsampwidth(2);wav.setframerate(rate);wav.writeframes(self.frames)
            self.reset_frames();self.future=self.pool.submit(self.process,buffer.getvalue())
            self.phone_state='processing'
            print('Sprachpause erkannt; Telefonabschnitt wird verarbeitet.',flush=True)

    def iterate(self):
        self.api.linphone_core_iterate(self.core)
        if self.active and self.api.linphone_call_get_state(self.active) in (13,14,19):
            self.api.linphone_call_stop_recording(self.active)
            self.api.linphone_call_unref(self.active);self.active=None;self.ready=False;self.player=None
            if self.future:self.future.cancel();self.future=None
            self.record.unlink(missing_ok=True)
            if not self.server['remote']:
                import main
                main.sessions.pop(self.session,None);main.pending_actions.pop(self.session,None)
            self.session='linphone-'+str(time.time_ns())
            self.phone_state='registered'
            print('Anruf beendet.',flush=True)
        if self.future and self.future.done():
            future=self.future;self.future=None
            try:
                kind,path=future.result()
                if kind=='hangup' and self.active:self.api.linphone_call_terminate(self.active)
                elif kind=='audio' and self.active and self.ready:
                    player=self.api.linphone_call_get_player(self.active)
                    if not player:raise RuntimeError('Linphone liefert keinen Anruf-Player.')
                    code=self.api.linphone_player_open(player,str(path).encode())
                    if code:raise RuntimeError('Anruf-WAV konnte nicht geöffnet werden (SDK '+str(code)+').')
                    code=self.api.linphone_player_start(player)
                    if code:raise RuntimeError('Anruf-Player konnte nicht starten (SDK '+str(code)+').')
                    self.player=player
                    self.phone_state='speaking'
                    with wave.open(str(path),'rb') as wav:
                        duration=wav.getnframes()/wav.getframerate()
                    # Some SDK players remain in Playing after EOF. Bound playback
                    # by the generated WAV duration so recording resumes reliably.
                    self.playback_until=time.monotonic()+duration+.3
                    print('Conrad-Wiedergabe im Telefon gestartet.',flush=True)
            except Exception as error:
                safe=str(error) if isinstance(error,RuntimeError) else type(error).__name__
                print('KI-Audio fehlgeschlagen: '+safe,flush=True)
        if self.player and (self.api.linphone_player_get_state(self.player)!=2 or time.monotonic()>=self.playback_until):
            self.api.linphone_player_close(self.player);self.player=None
            self.reset_frames()
            if self.record.exists():self.cursor=self.record.stat().st_size
            for path in self.temp.glob('reply-*.wav'):path.unlink(missing_ok=True)
            self.listening_since=time.monotonic();self.audio_notice=False;self.received_bytes=0
            self.phone_state='sleeping' if self.sleeping else 'listening'
            print('JARVIS hört jetzt im Telefon zu. Bitte sprechen und danach kurz pausieren.',flush=True)
        if self.ready:self.poll_audio()
        if time.monotonic()-self.last_status>=1:
            phone_status.write(self.phone_state);self.last_status=time.monotonic()
            self.reporter.state=self.phone_state

    def close(self):
        phone_status.write('offline')
        self.reporter.close()
        if self.active:
            self.api.linphone_call_stop_recording(self.active)
            self.api.linphone_call_terminate(self.active)
        self.api.linphone_core_stop(self.core)
        if self.active:self.api.linphone_call_unref(self.active);self.active=None
        self.api.linphone_core_cbs_unref(self.callbacks);self.api.linphone_core_unref(self.core)
        self.pool.shutdown(wait=True,cancel_futures=True)


def run():
    parser=argparse.ArgumentParser(description='JARVIS über echte Linphone-Internetanrufe')
    parser.add_argument('--check',action='store_true');parser.add_argument('--registration-test',action='store_true')
    parser.add_argument('--ask-password',action='store_true',help='Passwort lokal verdeckt abfragen, nicht speichern')
    parser.add_argument('--pair',metavar='CODE',help='Mit dem JARVIS-Server koppeln (Code aus dem Dashboard)')
    parser.add_argument('--server',help='Adresse des JARVIS-Servers für --pair')
    args=parser.parse_args()
    if args.pair:
        if not args.server:raise SystemExit('Bitte zusätzlich --server https://… angeben.')
        pair(args.pair,args.server);return
    if os.name!='nt':raise SystemExit('Dieser Telefon-Agent benötigt Windows.')
    folder=Path(os.environ.get('LINPHONE_SDK_DIR',r'C:\Program Files\Linphone'))
    sdk=SDK(folder)
    if args.check:
        import soundfile
        print('Linphone SDK:',sdk.lib.linphone_core_get_version().decode())
        print('Conrad-Decoder verfügbar:', 'MP3' in soundfile.available_formats());return
    if not os.environ.get('JARVIS_SIP_TARGET') or not os.environ.get('JARVIS_SIP_IDENTITY'):
        raise SystemExit('Eigene SIP-Identität und freigegebener iPhone-Empfänger fehlen.')
    config_path=Path(os.environ['LOCALAPPDATA'])/'linphone'/'linphonerc'
    if not config_path.exists():raise SystemExit('Bitte JARVIS-Konto zuerst in der Linphone-PC-App anmelden.')
    password=None
    if args.ask_password:
        import getpass
        phone_status.write('starting')
        password=getpass.getpass('Linphone-Passwort für das JARVIS-PC-Konto (nicht iPhone-Konto): ')
        if not password:raise SystemExit('Kein Passwort eingegeben.')
    with tempfile.TemporaryDirectory(prefix='jarvis-phone-') as directory:
        bot=PhoneBot(sdk,config_path,directory,password)
        password=None
        try:
            if sdk.lib.linphone_core_start(bot.core):raise RuntimeError('Linphone-Anmeldung konnte nicht starten.')
            deadline=time.monotonic()+30
            registered=False
            failed_since=None
            while time.monotonic()<deadline:
                bot.iterate()
                proxy=sdk.lib.linphone_core_get_default_proxy_config(bot.core)
                state=sdk.lib.linphone_proxy_config_get_state(proxy) if proxy else 0
                if state==2:registered=True;break
                if state==4:
                    if failed_since is None:failed_since=time.monotonic()
                    if time.monotonic()-failed_since<3:
                        time.sleep(.03);continue
                    error=sdk.lib.linphone_proxy_config_get_error_info(proxy)
                    code=sdk.lib.linphone_error_info_get_protocol_code(error) if error else 0
                    raise RuntimeError('Linphone-Anmeldung fehlgeschlagen (SIP '+str(code)+'). Bei 401 bitte das Passwort für jarvisfesrw in der normalen Linphone-App prüfen; nicht im Chat senden.')
                else:failed_since=None
                time.sleep(.03)
            if not registered:raise RuntimeError('Linphone-Anmeldung hat das Zeitlimit überschritten.')
            print('JARVIS-Telefonkonto verbunden. Antworten gehen nur in den Anruf, nicht an PC-Lautsprecher.',flush=True)
            bot.phone_state='registered';phone_status.write('registered')
            if args.registration_test:return
            while True:bot.iterate();time.sleep(.03)
        finally:bot.close()


if __name__=='__main__':
    try:run()
    except KeyboardInterrupt:print('JARVIS-Telefonagent beendet.')
    except (OSError,ValueError,RuntimeError) as error:
        phone_status.write('error')
        raise SystemExit(str(error))
