"""Öffentlicher Einstieg mit eigenem Zugangscode; Backend bleibt lokal."""
import asyncio
import json
import os
from pathlib import Path
import secrets
import time
import httpx
from web_runtime import JSONResponse, serve

ROOT=Path(__file__).resolve().parent


def config():
    values={}
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.strip().startswith('#'):
            key,value=line.split('=',1);values[key.strip()]=value.strip().strip('"').strip("'")
    return values


class PublicGateway:
    lifespan=None
    def __init__(self):
        values=config()
        self.public_token=values.get('JARVIS_PUBLIC_TOKEN','')
        self.backend_token=values.get('JARVIS_TOKEN','')
        if len(self.public_token)<32 or not self.backend_token:
            raise RuntimeError('Öffentlicher Zugangscode oder Backend-Zugangscode fehlt.')
        self.requests={}
        self.client=httpx.AsyncClient(base_url='http://127.0.0.1:8000',timeout=190)

    async def __call__(self,scope,receive,send):
        path,method=scope['path'],scope['method']
        headers={key.decode().lower():value.decode() for key,value in scope['headers']}
        assets={'/','/voice.js','/call.js','/dashboard.js'}
        get_paths={'/api/status','/api/telemetry','/api/tasks','/api/calls','/api/calls/all','/api/ai-settings'}
        post_paths={'/api/chat','/api/speak','/api/transcribe','/api/tasks/cancel','/api/calls/schedule','/api/calls/dismiss','/api/ai-settings'}
        if path=='/api/local-session':
            response=JSONResponse({'detail':'Für öffentlichen Zugriff bitte den öffentlichen Zugangscode eingeben.'},status_code=403)
        elif method=='GET' and path in assets:
            response=await self.forward(method,path,headers,b'')
        elif (method=='GET' and path in get_paths) or (method=='POST' and path in post_paths):
            address=headers.get('cf-connecting-ip',scope.get('client',('unknown',))[0])
            now=time.monotonic()
            self.requests={ip:timestamps for ip,timestamps in self.requests.items() if timestamps and now-timestamps[-1]<60}
            if address not in self.requests and len(self.requests)>=256:
                response=JSONResponse({'detail':'Zu viele Verbindungen.'},status_code=429)
            else:
                times=[value for value in self.requests.get(address,[]) if now-value<60]
                self.requests[address]=times
                if len(times)>=60:response=JSONResponse({'detail':'Bitte kurz warten.'},status_code=429)
                else:
                    times.append(now)
                    if not secrets.compare_digest(headers.get('authorization',''),'Bearer '+self.public_token):
                        response=JSONResponse({'detail':'Öffentlicher Zugangscode fehlt oder ist falsch.'},status_code=401)
                    else:
                        chunks,size=[],0
                        while True:
                            event=await receive();chunk=event.get('body',b'');size+=len(chunk)
                            if size>5_000_000:break
                            chunks.append(chunk)
                            if not event.get('more_body',False):break
                        response=JSONResponse({'detail':'Anfrage zu groß.'},status_code=413) if size>5_000_000 else await self.forward(method,path,headers,b''.join(chunks))
        else:response=JSONResponse({'detail':'Nicht gefunden.'},status_code=404)
        if method=='GET' and path=='/' and response.status_code==200:
            html=response.content.decode('utf-8').replace('Zugriff unterwegs ist noch nicht eingerichtet. Lokal läuft JARVIS auf deinem PC.', 'Öffentlicher HTTPS-Zugriff ist aktiv. Dein PC muss eingeschaltet bleiben.')
            response.content=html.encode('utf-8')
        await send({'type':'http.response.start','status':response.status_code,'headers':[(b'content-type',response.media_type.encode()),(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff')]})
        await send({'type':'http.response.body','body':response.content})

    async def forward(self,method,path,headers,body):
        from web_runtime import Response
        try:
            response=await self.client.request(method,path,headers={'Authorization':'Bearer '+self.backend_token,'Content-Type':headers.get('content-type','application/json')},content=body)
            return Response(response.content,media_type=response.headers.get('content-type','application/octet-stream'),status_code=response.status_code)
        except httpx.HTTPError:
            return JSONResponse({'detail':'JARVIS auf dem PC ist nicht erreichbar.'},status_code=502)


if __name__=='__main__':
    serve(PublicGateway(),host='127.0.0.1',port=8001)
