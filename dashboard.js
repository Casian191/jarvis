// Dashboardfunktionen ohne Texteingabe-Chat.
function cardText(parent,text,tag='p'){const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;}
async function refreshOverview(){
 if(!$('key').value)return;
 try{const data=await api('status');$('connectionBadge').textContent='Verbunden';$('connectionBadge').className='badge online';$('groqBadge').textContent=data.ai_configured?data.ai_provider+'-Key konfiguriert':data.ai_provider+'-Key fehlt';$('deviceCards').replaceChildren();
 const labels={pc:'Mein PC',server:'Server',iphone:'iPhone',quest:'Quest 3S',fire_tv:'Fire TV'};
 for(const device of data.devices){const row=document.createElement('div');row.className='deviceRow';cardText(row,labels[device.id]||device.id,'strong');const state=document.createElement('span');state.className='badge '+(['online','in_call','ringing','call_ready'].includes(device.status)?'online':'');state.textContent=({online:'Online',offline:'Offline',not_configured:'Nicht eingerichtet',manual_shortcuts:'Nicht im Anruf',in_call:'Im Linphone-Gespräch',ringing:'Anruf klingelt',call_ready:'Telefon bereit'})[device.status]||device.status;row.append(state);$('deviceCards').append(row)}
 $('memoryList').replaceChildren();const memories=Object.entries(data.memory);if(!memories.length)cardText($('memoryList'),'Keine gespeicherten Erinnerungen.');for(const [key,value] of memories){const row=document.createElement('div');row.className='memoryRow';cardText(row,key,'strong');cardText(row,value.value);$('memoryList').append(row)}
 }catch(e){$('connectionBadge').textContent='Nicht verbunden';$('connectionBadge').className='badge'}
}
function showNotice(text){$('notice').textContent=text;$('notice').hidden=false;}
$('newConversation').onclick=()=>{stopConversation();session=newId();sleepingVoice=false;$('shortcuts').replaceChildren();startConversation()};
$('sleepControl').onclick=async()=>{if(requestBusy)return;try{await sendMessage(sleepingVoice?'Aufwachen Jarvis':'Jarvis geh schlafen')}catch(e){showNotice(e.message)}};
setInterval(()=>{$('sleepControl').textContent=sleepingVoice?'JARVIS wecken':'Schlafmodus';$('callState').textContent=conversation?(sleepingVoice?'Wartet auf Weckbefehl':'Sprachverbindung aktiv'):'Nicht im Gespräch';$('callState').className='badge '+(conversation?'online':'')},500);
setInterval(()=>{if(!document.hidden){refreshOverview();refreshTasks()}},2500);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){refreshOverview();}});
$('cfgform').onsubmit=e=>{e.preventDefault();try{sessionStorage.setItem('jarvis-access',$('key').value);sessionStorage.setItem('jarvis-target',$('device').value)}catch(e){}$('dlg').close();refreshOverview();startConversation()};
try{$('key').value=sessionStorage.getItem('jarvis-access')||$('key').value;$('device').value=sessionStorage.getItem('jarvis-target')||'pc'}catch(e){}
refreshOverview();

function gib(value){return value==null?'–':(value/1073741824).toFixed(1)+' GB'}
function paintSystemDetails(d,online){
 $('cpuName').textContent=online?(d.processor||'Nicht verfügbar'):'Offline';
 $('cpuCores').textContent=online?(d.physical_cores??'–')+' / '+(d.threads??d.cores??'–'):'–';
 $('cpuClock').textContent=online&&d.cpu_frequency_mhz!=null?(d.cpu_frequency_mhz/1000).toFixed(2)+' GHz':'Nicht verfügbar';
 $('ramDetails').textContent=online?gib(d.ram_total_bytes)+' / '+gib(d.ram_used_bytes):'–';
 $('diskDetails').textContent=online?gib(d.disk_free_bytes)+' / '+gib(d.disk_total_bytes):'–';
 $('gpuDetails').textContent=online&&d.gpu_names?.length?d.gpu_names.join(', '):'Nicht verfügbar';
 $('osDetails').textContent=online?(d.os_version||d.platform||'Nicht verfügbar'):'–';
 $('sensorDetails').textContent=online&&d.temperature_sensors?.length?d.temperature_sensors.map(s=>s.name+': '+Number(s.celsius).toFixed(1)+' °C').join('\n'):'Temperatursensoren nicht verfügbar. Unter Windows ggf. LibreHardwareMonitor/OpenHardwareMonitor erforderlich.';
}
async function refreshAI(){
 if(!$('key').value)return;
 try{const info=await api('ai-settings');if(document.activeElement!==$('aiProvider'))$('aiProvider').value=info.selected;$('aiModel').textContent=info.name+' · '+info.model;for(const option of $('aiProvider').options){option.disabled=!info.available[option.value]}}catch(e){$('aiModel').textContent=e.message}
}
$('applyAI').onclick=async()=>{
 $('applyAI').disabled=true;
 try{const info=await api('ai-settings',{provider:$('aiProvider').value});showNotice(info.name+' ist jetzt aktiv — auch für neue Telefonanfragen.');await refreshAI();await refreshOverview()}
 catch(e){showNotice(e.message)}finally{$('applyAI').disabled=false}
};
setInterval(()=>{if(!document.hidden)refreshAI()},5000);refreshAI();

// Schreiben statt sprechen: Textnachricht an JARVIS
$('chatForm').addEventListener('submit',async e=>{
 e.preventDefault();const text=$('chatInput').value.trim();if(!text||requestBusy)return;
 if(!$('key').value){showNotice('Bitte zuerst unter Einstellungen anmelden (Zugangscode oder Passwort).');return}
 $('chatInput').value='';$('answerText').textContent='';voiceState('JARVIS denkt …');
 try{await sendMessage(text)}catch(err){voiceState(err.message);$('answerText').textContent='Fehler: '+err.message}
 finally{if(!conversation)voiceState('Bereit, Sir.')}
});
