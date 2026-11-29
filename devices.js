// Geräte koppeln, verwalten und Not-Aus.
const kindLabels={android:'Android',iphone:'iPhone',laptop:'Laptop',browser:'Browser',quest:'Quest',fire_tv:'Fire TV',pc_agent:'Windows-Agent'};
async function refreshDevices(){
 if(!$('key').value)return;
 try{
  const list=await api('devices/registered');$('deviceList').replaceChildren();
  if(!list.length){cardText($('deviceList'),'Noch keine gekoppelten Geräte.');return}
  for(const device of list){
   const row=document.createElement('div');row.className='memoryRow';
   cardText(row,device.name+' · '+(kindLabels[device.kind]||device.kind)+' · '+device.role,'strong');
   cardText(row,device.last_seen?'Zuletzt aktiv: '+new Date(device.last_seen*1000).toLocaleString('de-DE'):'Noch nicht verbunden');
   const remove=document.createElement('button');remove.type='button';remove.textContent='Entfernen';
   remove.onclick=async()=>{if(!confirm('Gerät „'+device.name+'“ wirklich entfernen? Es verliert sofort den Zugang.'))return;try{await api('devices/revoke',{device_id:device.id});refreshDevices()}catch(e){showNotice(e.message)}};
   row.append(remove);$('deviceList').append(row);
  }
 }catch(e){$('deviceList').replaceChildren();if(!/nicht freigegeben/.test(e.message))cardText($('deviceList'),e.message)}
}
$('pairKind').onchange=()=>{const agent=$('pairKind').value==='pc_agent';$('pairRole').disabled=agent};
$('pairCreate').onclick=async()=>{
 try{
  const data=await api('devices/pair-code',{name:$('pairName').value.trim(),kind:$('pairKind').value,role:$('pairKind').value==='pc_agent'?'agent':$('pairRole').value});
  const code=data.code.slice(0,5)+'-'+data.code.slice(5);
  $('pairCode').textContent=data.kind==='pc_agent'
   ?'Code: '+code+' · Am PC ausführen: python windows_agent.py --pair '+data.code+' --server '+location.origin
   :'Code: '+code+' · Auf dem neuen Gerät diese Seite öffnen → Einstellungen → Geräte koppeln → Code eingeben. Gültig 10 Minuten.';
  refreshDevices();
 }catch(e){$('pairCode').textContent=e.message}
};
$('pairRedeemButton').onclick=async()=>{
 try{
  const response=await fetch('/api/devices/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:$('pairRedeem').value})});
  const data=await response.json();if(!response.ok)throw Error(data.detail||'Kopplung fehlgeschlagen');
  if(data.role==='agent')throw Error('Dieser Code ist für den Windows-Agent, nicht für den Browser.');
  $('key').value=data.token;try{localStorage.setItem('jarvis-access',data.token);sessionStorage.setItem('jarvis-access',data.token)}catch(e){}
  $('pairRedeem').value='';showNotice('Gekoppelt als „'+data.name+'“. Dieses Gerät bleibt angemeldet.');refreshOverview();
 }catch(e){showNotice(e.message)}
};
$('emergencyStop').onclick=async()=>{
 try{if(typeof stopConversation==='function')stopConversation();const result=await api('stop',{});showNotice('Alles gestoppt, Sir. '+(result.agent_jobs?result.agent_jobs+' PC-Aufträge abgebrochen.':''))}catch(e){showNotice(e.message)}
};
try{if(!$('key').value)$('key').value=localStorage.getItem('jarvis-access')||''}catch(e){}
$('pairSection').addEventListener('toggle',()=>{if($('pairSection').open)refreshDevices()});

// Anmeldung mit Sirs Passwort: der Server gibt einen eigenen Gerätezugang zurück, der im Browser bleibt.
async function passwordLogin(){
 const password=$('loginPassword').value;if(!password)return;
 $('loginNote').textContent='Prüfe …';
 try{
  const name=/iPhone|iPad/.test(navigator.userAgent)?'iPhone':/Android/i.test(navigator.userAgent)?'Android':/Quest/i.test(navigator.userAgent)?'Quest':'Browser';
  const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password,device:name})});
  const d=await r.json();if(!r.ok)throw Error(d.detail||'Anmeldung fehlgeschlagen');
  $('key').value=d.token;try{localStorage.setItem('jarvis-access',d.token);sessionStorage.setItem('jarvis-access',d.token)}catch(e){}
  $('loginPassword').value='';$('loginNote').textContent='Angemeldet, Sir. Dieses Gerät bleibt angemeldet.';refreshOverview();
  if(typeof loadEmotions==='function')loadEmotions();
 }catch(e){$('loginNote').textContent=e.message}
}
$('loginButton').onclick=passwordLogin;
$('loginPassword').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();passwordLogin()}});
