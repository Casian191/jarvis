"""Kleiner HTTP/ASGI-Server mit Validierung, ausschließlich Standardbibliothek."""
import asyncio
import inspect
import json
import math
import mimetypes
from pathlib import Path
import re
import ssl
import threading
import types
from types import SimpleNamespace
from typing import get_args, get_origin
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MISSING = object()


class HTTPException(Exception):
    def __init__(self, status_code, detail):
        self.status_code, self.detail = status_code, detail


class Field:
    def __init__(self, default=MISSING, **constraints):
        self.default, self.constraints = default, constraints


class Model:
    def __init__(self, **data):
        for name, annotation in self.__class__.__annotations__.items():
            field = getattr(self.__class__, name, MISSING)
            rules = field.constraints if isinstance(field, Field) else {}
            default = field.default if isinstance(field, Field) else field
            value = data.get(name, default)
            if value is MISSING:
                raise ValueError('Fehlendes Feld: '+name)
            allowed = get_args(annotation) if get_origin(annotation) is types.UnionType else (annotation,)
            valid = any((value is None and kind is type(None)) or
                        (kind is float and isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)) or
                        (kind is int and type(value) is int) or
                        (kind not in (float,int,type(None)) and isinstance(value,kind)) for kind in allowed)
            if not valid:
                raise ValueError('Ungültiger Datentyp: '+name)
            if value is not None:
                if 'min_length' in rules and len(value)<rules['min_length']:raise ValueError('Feld zu kurz: '+name)
                if 'max_length' in rules and len(value)>rules['max_length']:raise ValueError('Feld zu lang: '+name)
                if 'ge' in rules and value<rules['ge']:raise ValueError('Wert zu klein: '+name)
                if 'le' in rules and value>rules['le']:raise ValueError('Wert zu groß: '+name)
                if 'pattern' in rules and not re.fullmatch(rules['pattern'],value):raise ValueError('Ungültiger Wert: '+name)
            setattr(self,name,value)

    @classmethod
    def model_validate(cls, value):
        if not isinstance(value,dict):raise ValueError('JSON-Objekt erwartet.')
        return cls(**value)

    @classmethod
    def model_validate_json(cls, value):
        return cls.model_validate(json.loads(value))

    def model_dump(self, exclude=None):
        return {name:getattr(self,name) for name in self.__class__.__annotations__ if name not in (exclude or ())}


class Response:
    def __init__(self, content, media_type='application/octet-stream', headers=None, status_code=200):
        self.content=content.encode() if isinstance(content,str) else content
        self.media_type,self.headers,self.status_code=media_type,headers or {},status_code


class JSONResponse(Response):
    def __init__(self, content, headers=None, status_code=200):
        super().__init__(json.dumps(content,ensure_ascii=False,allow_nan=False).encode(), 'application/json; charset=utf-8',headers,status_code)


class FileResponse(Response):
    def __init__(self,path,media_type=None):
        super().__init__(Path(path).read_bytes(),media_type or mimetypes.guess_type(str(path))[0] or 'application/octet-stream',{'Cache-Control':'no-store'})


class Request:
    def __init__(self,scope,receive):
        self.headers={key.decode().lower():value.decode() for key,value in scope['headers']}
        self.client=SimpleNamespace(host=scope['client'][0]) if scope.get('client') else None
        self.url=urlsplit(scope.get('scheme','http')+'://'+self.headers.get('host','localhost')+scope['path'])
        self.receive=receive
        self.body=None

    async def stream(self):
        if self.body is not None:
            yield self.body
            return
        chunks=[];size=0
        while True:
            event=await self.receive()
            if event['type']=='http.disconnect':raise HTTPException(400,'Verbindung getrennt.')
            chunk=event.get('body',b'');size+=len(chunk)
            if size>8_000_000:raise HTTPException(413,'Anfrage zu groß.')
            chunks.append(chunk)
            yield chunk
            if not event.get('more_body',False):break
        self.body=b''.join(chunks)

    async def json(self):
        if self.body is None:
            async for _ in self.stream():pass
        return json.loads(self.body)


class WebApp:
    def __init__(self,title='',lifespan=None):
        self.routes={}
        self.lifespan=lifespan

    def route(self,method,path):
        def register(function):
            self.routes[(method,path)]=function
            return function
        return register

    def get(self,path):return self.route('GET',path)
    def post(self,path):return self.route('POST',path)

    async def __call__(self,scope,receive,send):
        if scope['type']=='lifespan':
            event=await receive()
            context=self.lifespan(self) if self.lifespan else None
            if context:await context.__aenter__()
            await send({'type':'lifespan.startup.complete'})
            try:
                await receive()
            finally:
                if context:await context.__aexit__(None,None,None)
                await send({'type':'lifespan.shutdown.complete'})
            return
        try:
            function=self.routes.get((scope['method'],scope['path']))
            if not function:raise HTTPException(404,'Nicht gefunden.')
            request=Request(scope,receive)
            parameters={}
            for name,parameter in inspect.signature(function).parameters.items():
                annotation=parameter.annotation
                if annotation is Request or name=='request':parameters[name]=request
                elif inspect.isclass(annotation) and issubclass(annotation,Model):
                    try:parameters[name]=annotation.model_validate(await request.json())
                    except (ValueError,TypeError):raise HTTPException(422,'Ungültige Anfragefelder.')
            result=await function(**parameters)
            response=result if isinstance(result,Response) else JSONResponse(result)
        except HTTPException as error:
            response=JSONResponse({'detail':error.detail},status_code=error.status_code)
        except Exception:
            response=JSONResponse({'detail':'Interner Serverfehler.'},status_code=500)
        headers={**response.headers,'Content-Type':response.media_type,'Content-Length':str(len(response.content)),
                 'X-Content-Type-Options':'nosniff','Cache-Control':'no-store'}
        await send({'type':'http.response.start','status':response.status_code,'headers':[(k.encode(),v.encode()) for k,v in headers.items()]})
        await send({'type':'http.response.body','body':response.content})


def serve(app,host='127.0.0.1',port=8000,cert=None,key=None):
    loop=asyncio.new_event_loop()
    thread=threading.Thread(target=loop.run_forever,daemon=True)
    thread.start()
    context=app.lifespan(app) if app.lifespan else None
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):self.handle_http()
        def do_POST(self):self.handle_http()
        def handle_http(self):
            self.connection.settimeout(20)
            try:
                if self.headers.get('Transfer-Encoding'):
                    self.send_error(400);return
                size=int(self.headers.get('Content-Length','0'))
                if not 0<=size<=8_000_000:self.send_error(413);return
                body=self.rfile.read(size)
                if len(body)!=size:self.send_error(400);return
                scope={'type':'http','method':self.command,'path':urlsplit(self.path).path,'scheme':'https' if cert else 'http',
                       'client':self.client_address,'headers':[(k.lower().encode(),v.encode()) for k,v in self.headers.items()]}
                events=[]
                async def receive():return {'type':'http.request','body':body,'more_body':False}
                async def send(event):events.append(event)
                asyncio.run_coroutine_threadsafe(app(scope,receive,send),loop).result(timeout=240)
                self.send_response(events[0]['status'])
                for k,v in events[0]['headers']:self.send_header(k.decode(),v.decode())
                self.end_headers();self.wfile.write(events[1]['body'])
            except (ValueError,TimeoutError,OSError):
                self.close_connection=True
    server=ThreadingHTTPServer((host,port),Handler)
    server.daemon_threads=True
    if cert:
        tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.load_cert_chain(cert,key)
        server.socket=tls.wrap_socket(server.socket,server_side=True)
    try:
        if context:asyncio.run_coroutine_threadsafe(context.__aenter__(),loop).result()
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if context:asyncio.run_coroutine_threadsafe(context.__aexit__(None,None,None),loop).result()
        loop.call_soon_threadsafe(loop.stop);thread.join()
        loop.close()
