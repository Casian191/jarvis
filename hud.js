// JARVIS-HUD (Startseite): Design aus Sirs Vorlage, aber nur echte Daten – keine simulierten Werte.
const $=id=>document.getElementById(id);
const store={get(k,d){try{return localStorage.getItem(k)??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const params=new URLSearchParams(location.search);
if(params.has('overlay'))document.body.classList.add('overlay');
let key=store.get('jarvis-access',''),session=store.get('jarvis-hud-session','');
if(!session){session='hud-'+(crypto.randomUUID?crypto.randomUUID():Date.now());store.set('jarvis-hud-session',session)}
let state='idle',reqs=0,busy=false;
const LABEL={idle:'BEREIT',think:'DENKE NACH …',listen:'HÖRE ZU …',speak:'SPRICHT …',offline:'NICHT VERBUNDEN',sleep:'RUHEMODUS'};
const setState=s=>{state=s;$('state').textContent=LABEL[s]||s};
const pad=n=>String(n).padStart(2,'0');
const device=()=>/OculusBrowser|Quest/i.test(navigator.userAgent)?'quest':/iPhone|iPad/.test(navigator.userAgent)?'iphone':/Android/i.test(navigator.userAgent)?'android':'pc';

async function api(path,body){
 const r=await fetch('/api/'+path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 const data=await r.json().catch(()=>({}));
 if(!r.ok){const e=Error(typeof data.detail==='string'?data.detail:'HTTP '+r.status);e.status=r.status;throw e}
 return data;
}

/* Uhr */
function tick(){const d=new Date();$('clock').textContent=pad(d.getHours())+':'+pad(d.getMinutes())+':'+pad(d.getSeconds())}
tick();setInterval(tick,1000);
const net=()=>$('net').textContent=navigator.onLine?'online':'offline';
addEventListener('online',net);addEventListener('offline',net);net();

/* Telemetrie: echte Messwerte vom JARVIS-Server bzw. vom verbundenen PC */
const hist=Array(60).fill(null);let lastSeen=null;
function metric(k,v,text,percent){$('v-'+k).textContent=v==null?'–':text;$('b-'+k).style.width=v==null?'0%':Math.max(0,Math.min(100,percent??v))+'%'}
async function poll(){
 if(!key){$('srv').textContent='Zugangscode fehlt';$('sim').textContent='offline';return}
 try{
  const data=await api('telemetry');const all=data.devices||{};
  const src=all.pc&&all.pc.status==='online'?'pc':'server';const d=all[src]||{};const on=d.status==='online';
  metric('cpu',on?d.cpu_percent:null,Math.round(d.cpu_percent)+' %');
  metric('ram',on?d.ram_percent:null,Math.round(d.ram_percent)+' %');
  metric('tmp',on?d.temperature_c:null,Math.round(d.temperature_c)+' °C');
  const kb=on&&d.network_bytes_per_second!=null?d.network_bytes_per_second/1024:null;
  metric('net',kb,kb<1024?Math.round(kb)+' KB/s':(kb/1024).toFixed(1)+' MB/s',kb==null?null:Math.min(100,Math.log10(kb+1)*25));
  $('sim').textContent=on?'live · '+(src==='pc'?'PC':'Server'):'offline';
  $('srv').textContent='verbunden';
  if(on&&d.battery_percent!=null)$('bat').textContent=Math.round(d.battery_percent)+'%'+(d.charging?' lädt':'');
  $('s-cores').textContent=on&&(d.threads||d.cores)?(d.threads||d.cores):'–';
  const up=all.server&&all.server.uptime_seconds;if(up!=null)$('s-up').textContent=pad(Math.floor(up/3600))+':'+pad(Math.floor(up%3600/60));
  hist.push(on?d.cpu_percent??null:null);hist.shift();lastSeen=Date.now();
  if(state==='offline')setState('idle');
 }catch(e){
  $('srv').textContent=e.status===401?'Zugangscode ungültig':'nicht erreichbar';$('sim').textContent='offline';
  hist.push(null);hist.shift();if(!busy)setState('offline');
 }
}
if(navigator.getBattery)navigator.getBattery().then(b=>{const u=()=>{if($('bat').textContent==='n/v'||$('bat').dataset.local)$('bat').textContent=Math.round(b.level*100)+'%'+(b.charging?' lädt':''),$('bat').dataset.local='1'};u();b.onlevelchange=b.onchargingchange=u}).catch(()=>{});
setInterval(()=>{if(!document.hidden)poll()},3000);

/* Kugel und Graph (aus der Vorlage) */
function fit(c){const r=c.getBoundingClientRect(),d=devicePixelRatio||1;c.width=Math.max(1,r.width*d);c.height=Math.max(1,r.height*d);return[c.getContext('2d'),c.width,c.height,d]}
const orb=$('orb'),graph=$('graph');
const P=[];for(let i=0;i<420;i++){const y=1-2*(i+.5)/420,r=Math.sqrt(1-y*y),a=i*2.39996;P.push([Math.cos(a)*r,y,Math.sin(a)*r])}
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
let ang=0,pulse=0,level=0;
// Emotionen: „neutral“ bleibt im HUD blau, andere Emotionen färben die Kugel (selbst erstellt im Dashboard).
const HUD_BLUE=[60,150,255];let orbColor=[...HUD_BLUE],orbTarget=[...HUD_BLUE],moods=[],moodTimer=null;
const hexRGB=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const tint=(c,m,a)=>'rgba('+(c[0]*m|0)+','+(c[1]*m|0)+','+(c[2]*m|0)+','+a+')';
const towardWhite=(c,k)=>[c[0]+(255-c[0])*k,c[1]+(255-c[1])*k,c[2]+(255-c[2])*k];
function setMood(name){const m=moods.find(e=>e.name===name);orbTarget=!m||name==='neutral'?[...HUD_BLUE]:hexRGB(m.color);clearTimeout(moodTimer);if(m&&name!=='neutral')moodTimer=setTimeout(()=>setMood('neutral'),25000)}
async function loadMoods(){try{moods=await api('emotions')}catch(e){}}
function drawOrb(){
 for(let i=0;i<3;i++)orbColor[i]+=(orbTarget[i]-orbColor[i])*.05;const C=orbColor;
 const[x,w,h]=fit(orb),cx=w/2,cy=h/2,R=Math.min(w,h)*.3*(1+pulse*.05+level*.12);
 x.clearRect(0,0,w,h);
 const g=x.createRadialGradient(cx,cy,R*.1,cx,cy,R*1.5);g.addColorStop(0,tint(C,1,.55));g.addColorStop(.55,tint(C,.6,.25));g.addColorStop(1,tint(C,.6,0));
 x.fillStyle=g;x.beginPath();x.arc(cx,cy,R*1.5,0,7);x.fill();
 const ca=Math.cos(ang),sa=Math.sin(ang);
 for(const p of P){const X=p[0]*ca+p[2]*sa,Z=-p[0]*sa+p[2]*ca,k=(Z+1)/2;
  x.fillStyle=tint(towardWhite(C,.3+k*.4),1,(.15+k*.7));
  x.fillRect(cx+X*R,cy+p[1]*R,1.2+k*1.6,1.2+k*1.6)}
 x.lineWidth=Math.max(1,w/400);
 [[1.25,.5,[2,10]],[1.45,.3,[40,14,6,14]],[1.7,.22,[1,8]]].forEach(([m,al,dash],i)=>{
  x.save();x.translate(cx,cy);x.rotate(ang*(i%2?-1:1)*(1.2+i*.4));x.setLineDash(dash.map(v=>v*w/400));
  x.strokeStyle=tint(towardWhite(C,.35),1,al);x.beginPath();x.arc(0,0,R*m,0,7);x.stroke();x.restore()});
 x.setLineDash([]);x.strokeStyle=tint(towardWhite(C,.35),1,.35);
 [[-1,0],[1,0],[0,-1],[0,1]].forEach(([a,b])=>{x.beginPath();x.moveTo(cx+a*R*1.8,cy+b*R*1.8);x.lineTo(cx+a*R*2.1,cy+b*R*2.1);x.stroke()});
}
function drawGraph(){
 const[x,w,h]=fit(graph);x.clearRect(0,0,w,h);
 x.strokeStyle='rgba(120,190,255,.15)';for(let i=1;i<4;i++){x.beginPath();x.moveTo(0,h*i/4);x.lineTo(w,h*i/4);x.stroke()}
 x.strokeStyle='#5fb0ff';x.lineWidth=Math.max(1.5,w/260);x.beginPath();let open=false;
 hist.forEach((v,i)=>{if(v==null){open=false;return}const px=i/(hist.length-1)*w,py=h-(v/100)*h*.9-h*.05;open?x.lineTo(px,py):x.moveTo(px,py);open=true});x.stroke();
}
function frame(){
 const fast=state==='think'||state==='listen'||state==='speak';
 ang+=still?0:(fast?.03:.006);pulse=fast?Math.sin(Date.now()/160):Math.sin(Date.now()/900)*.5;
 if(!graph.offsetParent)drawOrb();else{drawOrb();drawGraph()}requestAnimationFrame(frame)}
frame();

/* Sprachausgabe (Conrad-Stimme vom Server) */
let audio=null;
async function speak(text){
 if(!text)return;setState('speak');
 try{const r=await fetch('/api/speak',{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify({text})});
  if(!r.ok)return;const url=URL.createObjectURL(await r.blob());audio=new Audio(url);
  await new Promise(res=>{audio.onended=audio.onerror=res;audio.play().catch(res)});URL.revokeObjectURL(url)}
 finally{audio=null;if(state==='speak')setState('idle')}
}

/* Anfrage */
async function ask(text,spoken=false){
 if(busy)return;busy=true;setState('think');$('reply').textContent='';reqs++;$('s-req').textContent=reqs;const t=performance.now();
 try{
  const d=await api('chat',{text,session,input_device:device(),output_device:device(),spoken});setMood(d.emotion||'neutral');
  $('reply').textContent=d.answer||(d.sleeping?'Ruhemodus. Mit „Hey JARVIS“ oder „Aufwachen JARVIS“ wecken.':'');
  $('s-lat').textContent=Math.round(performance.now()-t);
  for(const a of d.actions||[])if(a.tool==='iphone_shortcut_link'&&a.result&&a.result.url){const l=document.createElement('a');l.href=a.result.url;l.textContent=' · Kurzbefehl öffnen';l.style.color='var(--b2)';$('reply').append(l)}
  busy=false;
  if(d.sleeping)setState('sleep');else if(d.answer&&(spoken||$('voiceOut').checked))await speak(d.answer);else setState('idle');
 }catch(e){busy=false;$('reply').textContent=e.status===401?'Zugangscode fehlt oder ist ungültig – Einstellungen öffnen.':'Fehler: '+e.message;setState(e.status===401?'offline':'idle')}
}
$('bottom').addEventListener('submit',e=>{e.preventDefault();const t=$('cmd').value.trim();if(!t)return;$('cmd').value='';ask(t)});

/* Mikrofon: einmal drücken, sprechen, Pause beendet die Aufnahme */
let recorder=null,stream=null;
async function listen(){
 if(recorder){recorder.stop();return}
 if(audio){audio.pause();audio=null}
 if(!window.isSecureContext||!navigator.mediaDevices?.getUserMedia){$('reply').textContent='Mikrofon braucht HTTPS (oder localhost).';return}
 try{stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}})}
 catch(e){$('reply').textContent='Mikrofon blockiert – in den Browser-Einstellungen erlauben.';return}
 const mime=['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(t=>window.MediaRecorder&&MediaRecorder.isTypeSupported(t));
 if(!mime){$('reply').textContent='Dieser Browser kann nicht aufnehmen.';stream.getTracks().forEach(t=>t.stop());return}
 const ctx=new (window.AudioContext||window.webkitAudioContext)();const an=ctx.createAnalyser();an.fftSize=1024;ctx.createMediaStreamSource(stream).connect(an);
 const buf=new Float32Array(an.fftSize),parts=[];let heard=false,last=Date.now();const began=Date.now();
 recorder=new MediaRecorder(stream,{mimeType:mime});recorder.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
 setState('listen');$('mic').setAttribute('aria-pressed','true');$('reply').textContent='';
 const meter=setInterval(()=>{an.getFloatTimeDomainData(buf);let s=0;for(const v of buf)s+=v*v;const rms=Math.sqrt(s/buf.length);level=Math.min(1,rms*12);
  if(rms>.018){last=Date.now();if(Date.now()-began>250)heard=true}
  if((heard&&Date.now()-last>1400)||Date.now()-began>30000||(!heard&&Date.now()-began>8000))recorder.stop()},100);
 recorder.onstop=async()=>{clearInterval(meter);level=0;stream.getTracks().forEach(t=>t.stop());ctx.close().catch(()=>{});recorder=null;$('mic').setAttribute('aria-pressed','false');
  if(!heard){setState('idle');return}
  setState('think');
  try{const r=await fetch('/api/transcribe',{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':mime.split(';')[0]},body:new Blob(parts,{type:mime})});
   const d=await r.json();if(!r.ok)throw Error(d.detail||'Spracherkennung fehlgeschlagen');
   const text=(d.text||'').trim();if(!text){setState('idle');return}
   $('cmd').placeholder='„'+text+'“';await ask(text,true);$('cmd').placeholder='Befehl an JARVIS …';
  }catch(e){$('reply').textContent=e.message;setState('idle')}
 };
 recorder.start();
}
$('mic').onclick=listen;

/* Einstellungen */
// Download der iPhone-App immer über die HTTPS-Adresse (sslip), auch wenn das HUD über die IP geöffnet ist.
if(/^\d{1,3}(\.\d{1,3}){3}$/.test(location.hostname))$('ipaLink').href='https://jarvis.'+location.hostname.replace(/\./g,'-')+'.sslip.io/download';
$('voiceOut').checked=store.get('jarvis-hud-voice','1')==='1';
$('cfg').onclick=()=>{$('key').value=key;$('cfgNote').textContent='';$('dlg').showModal()};
$('cancel').onclick=()=>$('dlg').close();
$('stopAll').onclick=async()=>{try{if(audio)audio.pause();if(recorder)recorder.stop();const r=await api('stop',{});$('cfgNote').textContent='Alles gestoppt, Sir.'+(r.agent_jobs?' '+r.agent_jobs+' PC-Aufträge abgebrochen.':'')}catch(e){$('cfgNote').textContent=e.message}};
$('cfgform').addEventListener('submit',async e=>{
 e.preventDefault();store.set('jarvis-hud-voice',$('voiceOut').checked?'1':'0');
 const password=$('hudPassword').value;
 if(password){
  try{const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password,device:device()})});
   const d=await r.json();if(!r.ok)throw Error(d.detail||'Anmeldung fehlgeschlagen');
   key=d.token;$('hudPassword').value='';store.set('jarvis-access',key);$('dlg').close();poll();loadMoods();return;
  }catch(err){$('cfgNote').textContent=err.message;return}
 }
 const code=$('pair').value.trim();
 if(code){
  try{const r=await fetch('/api/devices/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code})});
   const d=await r.json();if(!r.ok)throw Error(d.detail||'Kopplung fehlgeschlagen');
   if(d.role==='agent')throw Error('Dieser Code ist für den Windows-Agent.');
   key=d.token;$('pair').value='';
  }catch(err){$('cfgNote').textContent=err.message;return}
 }else key=$('key').value.trim();
 store.set('jarvis-access',key);$('dlg').close();poll();
});

/* Start: am PC automatisch anmelden, sonst gespeicherter Gerätezugang */
(async()=>{
 try{const r=await fetch('/api/local-session',{cache:'no-store'});if(r.ok){key=(await r.json()).token;store.set('jarvis-access',key)}}catch(e){}
 await poll();
 if(key)loadMoods();
 if(!key){$('reply').textContent='Willkommen, Sir. Bitte unter Einstellungen den Zugangscode oder einen Kopplungscode eingeben.';setState('offline')}
 else if(params.has('voice'))listen();
})();
if('serviceWorker' in navigator&&window.isSecureContext)navigator.serviceWorker.register('/sw.js').catch(()=>{});
