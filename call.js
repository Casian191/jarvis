// Anrufoberfläche für die aktive Website, kein Telefon-/CallKit-Dienst.
let ringtoneContext=null,ringTimer=null,callPollBusy=false,incomingCall=null;
let callGreeting='';
const handledCalls=new Set();
function enableRingtone(){
  const Context=window.AudioContext||window.webkitAudioContext;
  if(Context){ringtoneContext??=new Context();ringtoneContext.resume().catch(()=>{})}
}
function ringOnce(){
  if(!ringtoneContext||ringtoneContext.state!=='running')return;
  const oscillator=ringtoneContext.createOscillator(),gain=ringtoneContext.createGain();
  oscillator.frequency.value=620;oscillator.connect(gain);gain.connect(ringtoneContext.destination);
  const start=ringtoneContext.currentTime;gain.gain.setValueAtTime(0.08,start);gain.gain.exponentialRampToValueAtTime(0.001,start+0.6);
  oscillator.start(start);oscillator.stop(start+0.65);
}
function stopRinging(){clearInterval(ringTimer);ringTimer=null;}
async function pollCalls(){
  if(callPollBusy||incomingCall||!$('key').value)return;
  callPollBusy=true;
  try{
    const jobs=await api('calls');
    const job=jobs.find(j=>!handledCalls.has(j.id));
    if(job){
      incomingCall=job;stopConversation();$('incomingReason').textContent=job.prompt;
      if(!$('callDialog').open)$('callDialog').showModal();
      ringOnce();ringTimer=setInterval(ringOnce,1800);
    }
  }catch(e){/* Connection indicator is already shown by telemetry. */}
  finally{callPollBusy=false}
}
async function closeIncoming(){
  stopRinging();const job=incomingCall;incomingCall=null;
  if($('callDialog').open)$('callDialog').close();
  if(job){handledCalls.add(job.id);try{await api('calls/dismiss',{task_id:job.id})}catch(e){}}
  return job;
}
$('talk').textContent='JARVIS anrufen';$('stop').textContent='Auflegen';
$('talk').onclick=()=>{enableRingtone();startConversation()};
$('enableCalls').onclick=()=>{enableRingtone();$('enableCalls').textContent='Klingelton aktiviert';ringOnce();pollCalls()};
$('acceptCall').onclick=async()=>{enableRingtone();const job=await closeIncoming();callGreeting=job?'Ich bin da, Sir. '+job.prompt:'';startConversation()};
$('declineCall').onclick=()=>closeIncoming();
$('callDialog').addEventListener('cancel',e=>{e.preventDefault();closeIncoming()});
window.addEventListener('pagehide',stopRinging);
setInterval(pollCalls,3000);
