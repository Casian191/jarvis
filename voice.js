let waitingFinish=false;
function finishOnPhone(){const selected=$('inputDevice').value;if(selected!=='auto')return ['iphone','android'].includes(selected);return /iPhone|iPad|Android/i.test(navigator.userAgent)&&!/OculusBrowser|Quest|Mobile VR/i.test(navigator.userAgent)}
// Ohne HTTPS gibt der Browser kein Mikrofon frei: direkt zur HTTPS-Adresse (sslip) verlinken.
function secureAddress(){const h=location.hostname;return /^\d{1,3}(\.\d{1,3}){3}$/.test(h)?'https://jarvis.'+h.replace(/\./g,'-')+'.sslip.io/':'https://'+location.host+'/'}
function showSecureLink(){if(window.isSecureContext||document.getElementById('secureLink'))return;const a=document.createElement('a');a.id='secureLink';a.href=secureAddress();a.textContent='🔒 Für Mikrofon und Sprache: '+secureAddress();a.style.cssText='position:fixed;top:8px;left:50%;transform:translateX(-50%);z-index:50;padding:8px 14px;background:#ff8549;color:#201109;text-decoration:none;border-radius:3px;font-weight:600';document.body.append(a)}
showSecureLink();
// Ersatz, wenn die Server-Spracherkennung (Groq) nicht verfügbar ist: eingebaute Browser-Erkennung.
const BrowserSTT=window.SpeechRecognition||window.webkitSpeechRecognition;
let useBrowserSTT=false,browserRec=null;
function recognizeTurn(maxWait){
  return new Promise(resolve=>{
    const rec=new BrowserSTT();rec.lang='de-DE';rec.interimResults=false;rec.continuous=false;rec.maxAlternatives=1;
    let done=false,text='';
    const finish=value=>{if(done)return;done=true;clearTimeout(timer);browserRec=null;try{rec.stop()}catch(e){}resolve(value)};
    rec.onresult=e=>{text=Array.from(e.results).map(r=>r[0].transcript).join(' ')};
    rec.onend=()=>finish(text.trim()||null);
    rec.onerror=e=>finish(['not-allowed','service-not-allowed'].includes(e.error)?{error:e.error}:(text.trim()||null));
    const timer=setTimeout(()=>finish(text.trim()||null),Math.min(maxWait,30000));
    browserRec=rec;voiceState(sleepingVoice?'Schlafmodus · wartet auf Aufwachen':'Ich höre zu … Sprich jetzt.');
    try{rec.start()}catch(e){finish(null)}
  });
}
let sleepingVoice=false,sleepAfter=45000,lastActivity=Date.now();
let conversation=false, voiceGeneration=0, micStream=null, audioContext=null, recorder=null, meter=null;
const voiceState=text=>$('voiceStatus').textContent=text;
let speechAudio=null,speechAbort=null,speechFinish=null;
async function speakAnswer(text){
  voiceState('Conrad bereitet die Antwort vor …');
  const controller=new AbortController();speechAbort=controller;
  let url=null;
  try{
    const response=await fetch('/api/speak',{method:'POST',headers:{Authorization:'Bearer '+$('key').value,'Content-Type':'application/json'},body:JSON.stringify({text}),signal:controller.signal});
    if(!response.ok){const error=await response.json();throw Error(error.detail||'Sprachausgabe fehlgeschlagen')}
    const blob=await response.blob();if(controller.signal.aborted)return;
    url=URL.createObjectURL(blob);const audio=new Audio(url);speechAudio=audio;voiceState('JARVIS spricht …');
    await new Promise((resolve,reject)=>{speechFinish=resolve;audio.onended=resolve;audio.onerror=()=>reject(Error('Audio konnte nicht abgespielt werden.'));audio.play().catch(()=>reject(Error('Tonwiedergabe blockiert. Mit JARVIS sprechen erneut drücken.')))});
  }catch(e){if(e.name!=='AbortError')throw e}
  finally{if(url)URL.revokeObjectURL(url);if(speechAbort===controller){speechAudio=null;speechAbort=null;speechFinish=null}}
}
function releaseMicrophone(){
  clearInterval(meter);meter=null;
  if(recorder&&recorder.state!=='inactive')recorder.stop();recorder=null;
  if(micStream)micStream.getTracks().forEach(t=>t.stop());micStream=null;
  if(audioContext)audioContext.close().catch(()=>{});audioContext=null;
}
function stopConversation(){
  conversation=false;voiceGeneration++;releaseMicrophone();if(browserRec){try{browserRec.abort()}catch(e){}browserRec=null}
  if(speechAbort)speechAbort.abort();if(speechAudio)speechAudio.pause();if(speechFinish)speechFinish();
  $('talk').disabled=false;$('stop').disabled=true;voiceState('Sprachmodus aus');
}
async function startConversation(){
  if(conversation)return;
  if(requestBusy)return voiceState('Bitte warten, bis die aktuelle Antwort fertig ist.');
  try{
    if(!window.isSecureContext){showSecureLink();throw Error('Mikrofon braucht HTTPS. Bitte die sichere Adresse öffnen (Link oben).')}
    if(!BrowserSTT&&(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder))throw Error('Mikrofonaufnahme nicht verfügbar. Seite in Edge/Chrome unter localhost oder HTTPS öffnen.');
    const status=await api('status');if(!status.ai_configured)throw Error('KI-API-Key fehlt. In .env eintragen und JARVIS neu starten.');
    sleepAfter=(status.voice?.sleep_timeout||45)*1000;lastActivity=Date.now();
    if(sleepingVoice){sleepingVoice=false;try{await api('chat',{text:'Aufwachen Jarvis',session})}catch(e){}}
    conversation=true;const generation=++voiceGeneration;$('talk').disabled=true;$('stop').disabled=false;
    // Start TTS from the user's click to enable browser audio playback.
    await speakAnswer('Bereit, Sir.');
    while(conversation&&generation===voiceGeneration){
      const remaining=Math.max(1000,sleepAfter-(Date.now()-lastActivity));let text='';
      if(useBrowserSTT){
        const heard=await recognizeTurn(remaining);
        if(!conversation||generation!==voiceGeneration)break;
        if(heard&&heard.error)throw Error('Mikrofon für die Spracherkennung blockiert. In den Browser-Einstellungen erlauben.');
        if(!heard){if(Date.now()-lastActivity>=sleepAfter){restMode('keine Aktivität');break}continue}
        text=heard.trim();lastActivity=Date.now();
      }else{
        const blob=await recordTurn(generation,remaining);
        if(!conversation||generation!==voiceGeneration)break;
        if(!blob){if(Date.now()-lastActivity>=sleepAfter){restMode('keine Aktivität');break}continue}
        lastActivity=Date.now();
        if(!sleepingVoice)voiceState('Ich verstehe deine Worte …');
        const response=await fetch('/api/transcribe',{method:'POST',headers:{Authorization:'Bearer '+$('key').value,'Content-Type':blob.type},body:blob});
        const data=await response.json();
        if(!response.ok){
          // Server-Erkennung gesperrt/defekt → auf Browser-Erkennung umschalten, falls vorhanden.
          if(BrowserSTT&&response.status!==401){useBrowserSTT=true;voiceState('Server-Spracherkennung nicht verfügbar – nutze die Browser-Erkennung. Bitte noch einmal sprechen.');await speakAnswer('Bitte noch einmal, Sir.');continue}
          throw Error(data.detail||'Spracherkennung fehlgeschlagen');
        }
        if(!conversation||generation!==voiceGeneration)break;
        text=(data.text||'').trim();
      }
      if(!text)continue;
      if(/^(stopp|stop|gespräch beenden|stoppe das gespräch)[.!]?$/i.test(text)){stopConversation();break}
      if(!sleepingVoice)voiceState('JARVIS denkt …');await sendMessage(text,generation);
      lastActivity=Date.now();
      // Im Ruhemodus wird das Mikrofon abgeschaltet: kein Audio geht mehr an den Server.
      if(sleepingVoice){restMode('auf Befehl');break}
    }
  }catch(e){stopConversation();voiceState(e.name==='NotAllowedError'?'Mikrofon blockiert. Mikrofonzugriff in den Browserberechtigungen erlauben.':e.message);line('Sprache: '+$('voiceStatus').textContent)}
}
function restMode(reason){
  stopConversation();sleepingVoice=true;
  voiceState('Ruhemodus ('+reason+') · Mikrofon ist aus. Zum Aufwecken „JARVIS wecken“ oder „Sprachmodus starten“ drücken.');
}
async function recordTurn(generation,maxWait=30000){
  voiceState(sleepingVoice?'Schlafmodus · Mikrofon wartet auf Aufwachen, JARVIS':waitingFinish?'Ich höre weiter zu · zum Antworten fertig sagen':finishOnPhone()?'Ich höre zu · zum Antworten fertig sagen.':'Ich höre zu … Sprich jetzt.');
  const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
  if(!conversation||generation!==voiceGeneration){stream.getTracks().forEach(t=>t.stop());return null}
  micStream=stream;
  const Context=window.AudioContext||window.webkitAudioContext;
  audioContext=new Context();await audioContext.resume();
  const source=audioContext.createMediaStreamSource(stream), analyser=audioContext.createAnalyser();analyser.fftSize=1024;source.connect(analyser);
  const samples=new Float32Array(analyser.fftSize);
  const mime=['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(t=>MediaRecorder.isTypeSupported(t));
  if(!mime)throw Error('Browser bietet kein unterstütztes Audioformat an. Bitte Edge oder Chrome verwenden.');
  const current=new MediaRecorder(stream,{mimeType:mime});recorder=current;
  return new Promise((resolve,reject)=>{
    let parts=[],heard=false,voiced=0,lastSound=Date.now(),began=Date.now();
    current.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};
    current.onerror=()=>{releaseMicrophone();reject(Error('Mikrofonaufnahme fehlgeschlagen.'))};
    current.onstop=()=>{const blob=heard?new Blob(parts,{type:mime}):null;releaseMicrophone();resolve(blob)};
    current.start();
    meter=setInterval(()=>{
      analyser.getFloatTimeDomainData(samples);let sum=0;for(const x of samples)sum+=x*x;
      const sound=Math.sqrt(sum/samples.length)>0.018,now=Date.now();
      if(sound){voiced+=100;lastSound=now;if(voiced>=300)heard=true}
      if(!conversation||generation!==voiceGeneration||(heard&&now-lastSound>1400)||now-began>30000||(!heard&&now-began>maxWait)){clearInterval(meter);meter=null;if(current.state!=='inactive')current.stop()}
    },100);
  });
}
$('talk').onclick=startConversation;$('stop').onclick=stopConversation;

$('testvoice').onclick=async()=>{stopConversation();try{await speakAnswer('Hallo, ich bin JARVIS. Stimmtest für Sir.');voiceState('Stimmtest beendet.')}catch(e){voiceState(e.message)}};
window.addEventListener('pagehide',stopConversation);
async function autoStartJarvis(){
  voiceState('JARVIS verbindet sich …');
  try{
    const response=await fetch('/api/local-session',{cache:'no-store'});
    if(response.ok){const data=await response.json();$('key').value=data.token;await refresh();if(!visualOnly)await startConversation()}
    else{
      // Gekoppeltes Gerät (Handy, iPhone-App): gespeicherter Gerätezugang; ?voice=1 startet sofort das Gespräch.
      let saved='';try{saved=localStorage.getItem('jarvis-access')||''}catch(e){}
      if(saved){$('key').value=saved;await refresh();if(new URLSearchParams(location.search).has('voice'))await startConversation();else voiceState('Verbunden · „Sprachmodus starten“ drücken.')}
      else voiceState('Zugangscode eingeben oder dieses Gerät unter Einstellungen → Geräte koppeln verbinden.');
    }
  }catch(e){voiceState('Automatischer Start fehlgeschlagen. Sprachgespräch starten drücken.');}
}
autoStartJarvis();
if('serviceWorker' in navigator&&window.isSecureContext)navigator.serviceWorker.register('/sw.js').catch(()=>{});
