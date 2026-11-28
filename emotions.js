// Emotionen: Farbe der Kugel je nach Stimmung der Antwort, und Editor zum Erstellen eigener Emotionen.
let emotionList=[],emotionTimer=null;
const hexRGB=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
async function loadEmotions(){try{emotionList=await api('emotions');setEmotion('neutral',true)}catch(e){}}
function setEmotion(name,quiet){
 const found=emotionList.find(e=>e.name===name)||emotionList.find(e=>e.name==='neutral');
 if(!found)return;
 orbTarget=hexRGB(found.color);
 clearTimeout(emotionTimer);
 // nach 25 Sekunden zurück zur Grundfarbe
 if(name!=='neutral')emotionTimer=setTimeout(()=>setEmotion('neutral',true),25000);
 if(!quiet&&name!=='neutral'&&$('state'))$('state').title='Emotion: '+name;
}
function emotionRow(item){
 const row=document.createElement('div');row.className='memoryRow';row.style.display='grid';row.style.gridTemplateColumns='minmax(90px,1fr) 52px 2fr auto auto';row.style.gap='6px';row.style.alignItems='center';
 const name=document.createElement('input');name.value=item.name;name.maxLength=24;name.placeholder='name';name.setAttribute('aria-label','Name der Emotion');
 const color=document.createElement('input');color.type='color';color.value=item.color;color.setAttribute('aria-label','Farbe');color.style.height='34px';color.style.padding='2px';
 const text=document.createElement('input');text.value=item.description||'';text.maxLength=120;text.placeholder='wann passt diese Emotion?';text.setAttribute('aria-label','Beschreibung');
 const test=document.createElement('button');test.type='button';test.textContent='Vorschau';
 test.onclick=()=>{orbTarget=hexRGB(color.value);clearTimeout(emotionTimer);emotionTimer=setTimeout(()=>setEmotion('neutral',true),6000)};
 const del=document.createElement('button');del.type='button';del.textContent='✕';del.setAttribute('aria-label','Emotion löschen');
 del.onclick=()=>{if(name.value.trim()==='neutral'){$('emoNotice').textContent='„neutral“ ist die Grundfarbe und bleibt.';return}row.remove()};
 row.append(name,color,text,test,del);return row;
}
function renderEmotions(list){$('emoList').replaceChildren(...list.map(emotionRow))}
function collectEmotions(){return[...$('emoList').children].map(r=>{const[n,c,t]=r.querySelectorAll('input');return{name:n.value.trim().toLowerCase(),color:c.value,description:t.value.trim()}}).filter(e=>e.name)}
$('emotionOpen').onclick=async()=>{$('emoNotice').textContent='';try{emotionList=await api('emotions')}catch(e){$('emoNotice').textContent=e.message}renderEmotions(emotionList);$('emoDlg').showModal()};
$('emoClose').onclick=()=>{setEmotion('neutral',true);$('emoDlg').close()};
$('emoAdd').onclick=()=>{$('emoList').append(emotionRow({name:'',color:'#ffffff',description:''}));$('emoList').lastChild.querySelector('input').focus()};
$('emoSave').onclick=async()=>{try{emotionList=await api('emotions',{emotions:collectEmotions()});renderEmotions(emotionList);setEmotion('neutral',true);$('emoNotice').textContent='Gespeichert, Sir. JARVIS nutzt die Emotionen ab der nächsten Antwort.'}catch(e){$('emoNotice').textContent=e.message}};
$('emoReset').onclick=async()=>{if(!confirm('Alle Emotionen auf den Standard zurücksetzen?'))return;try{emotionList=await api('emotions/reset',{});renderEmotions(emotionList);setEmotion('neutral',true);$('emoNotice').textContent='Standard wiederhergestellt.'}catch(e){$('emoNotice').textContent=e.message}};
// Emotionen laden, sobald ein Zugangscode vorhanden ist
(function waitForKey(){if($('key').value)loadEmotions();else setTimeout(waitForKey,1500)})();
