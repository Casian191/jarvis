// Gedächtnis-Verwaltung: suchen, bearbeiten, löschen, sichern, exportieren, importieren.
const memNote=text=>{$('memNotice').textContent=text};
let memTimer=null;
async function loadMemories(){
 try{
  const list=await api('memory?q='+encodeURIComponent($('memSearch').value.trim()));
  $('memEntries').replaceChildren();
  if(!list.length){cardText($('memEntries'),$('memSearch').value?'Keine Treffer.':'Noch keine Erinnerungen gespeichert.');return}
  for(const item of list){
   const row=document.createElement('div');row.className='memoryRow';
   cardText(row,item.key+' · '+item.category,'strong');
   const value=document.createElement('input');value.value=item.value;value.maxLength=4000;value.setAttribute('aria-label','Inhalt von '+item.key);row.append(value);
   cardText(row,'Geändert: '+new Date(item.updated*1000).toLocaleString('de-DE'),'small');
   const save=document.createElement('button');save.type='button';save.textContent='Ändern';
   save.onclick=async()=>{try{await api('memory',{key:item.key,value:value.value,category:item.category});memNote('Gespeichert: '+item.key);loadMemories()}catch(e){memNote(e.message)}};
   const remove=document.createElement('button');remove.type='button';remove.textContent='Vergessen';
   remove.onclick=async()=>{if(!confirm('„'+item.key+'“ endgültig vergessen?'))return;try{await api('memory/delete',{key:item.key});memNote('Vergessen: '+item.key);loadMemories()}catch(e){memNote(e.message)}};
   row.append(save,remove);$('memEntries').append(row);
  }
 }catch(e){memNote(e.message)}
}
async function loadBackups(){
 try{const list=await api('backups');$('memBackups').replaceChildren();
  if(!list.length){cardText($('memBackups'),'Noch keine Sicherung vorhanden.');return}
  for(const item of list.slice(0,14))cardText($('memBackups'),new Date(item.created*1000).toLocaleString('de-DE')+' · '+item.name+' · '+Math.round(item.size/1024)+' KB','small');
 }catch(e){$('memBackups').replaceChildren();cardText($('memBackups'),e.message)}
}
$('memoryOpen').onclick=()=>{$('memDlg').showModal();loadMemories()};
$('memClose').onclick=()=>$('memDlg').close();
$('memSearch').oninput=()=>{clearTimeout(memTimer);memTimer=setTimeout(loadMemories,250)};
$('memAdd').onclick=async()=>{
 try{await api('memory',{key:$('memKey').value.trim(),value:$('memValue').value,category:$('memCategory').value});memNote('Gespeichert: '+$('memKey').value);$('memKey').value='';$('memValue').value='';loadMemories()}catch(e){memNote(e.message)}
};
$('memBackupSection').addEventListener('toggle',()=>{if($('memBackupSection').open)loadBackups()});
$('memBackup').onclick=async()=>{try{const r=await api('backups',{});memNote('Sicherung erstellt: '+r.created);loadBackups()}catch(e){memNote(e.message)}};
$('memExport').onclick=async()=>{
 try{const data=await api('memory/export');const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,1)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='jarvis-gedaechtnis-'+new Date().toISOString().slice(0,10)+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);memNote('Export erstellt.')}catch(e){memNote(e.message)}
};
$('memImportFile').onchange=async()=>{
 const file=$('memImportFile').files[0];if(!file)return;
 try{const data=JSON.parse(await file.text());const overwrite=confirm('Vorhandene Einträge mit gleicher Bezeichnung überschreiben? (Abbrechen = nur neue übernehmen)');
  const r=await api('memory/import',{memories:data,overwrite});memNote(r.imported+' Erinnerungen importiert.');loadMemories()}catch(e){memNote('Import fehlgeschlagen: '+e.message)}
 finally{$('memImportFile').value=''}
};
