'use strict';
const editor=document.querySelector('#source'), frame=document.querySelector('#frame'), mirror=document.querySelector('#mirror'), popup=document.querySelector('#popup'), options=document.querySelector('#options'), problem=document.querySelector('#problem'), detail=document.querySelector('#detail'), language=document.querySelector('#language'), status=document.querySelector('#status'), highlights=document.querySelector('#highlights');
let result={completions:[],diagnostics:[]}, selected=0, request=0, timer, dismissed=false, fallbackUndo=[], dismissedAdvice=new Set(), currentAdvice=null;
const guideBox=document.querySelector("#guide"),guideTitle=document.querySelector("#guideTitle"),guideDescription=document.querySelector("#guideDescription"),guideFacts=document.querySelector("#guideFacts"),dismissAdvice=document.querySelector("#dismissAdvice");
const adviceKey=d=>`${language.value}:${d.id}:${d.fingerprint}`;
const labels={en:{note:'Tab indents · Shift+Tab unindents · Enter / click accept suggestions · ↑ ↓ choose · Esc dismiss · Ctrl+Z undo',example:'Load example',compile:'Check & compile',ready:'Ready',valid:'Valid Nirvana',incomplete:'Keep typing',failed:'Editor assistance unavailable',check:'Compilation passed. Roblox Studio execution is separate.'},ro:{note:'Tab indentează · Shift+Tab reduce indentarea · Enter / clic acceptă sugestia · ↑ ↓ aleg · Esc închide · Ctrl+Z anulează',example:'Încarcă exemplul',compile:'Verifică și compilează',ready:'Pregătit',valid:'Cod Nirvana valid',incomplete:'Continuă să scrii',failed:'Asistența editorului nu este disponibilă',check:'Compilarea a reușit. Execuția în Roblox Studio se verifică separat.'}};
const text=()=>labels[language.value];
const output=document.querySelector('#output'),copyLuau=document.querySelector('#copyLuau'),outputStatus=document.querySelector('#outputStatus');
let compilation=null,compileRequest=0;
const outputLabels={en:{copy:'Copy Entire Luau',empty:'Compile to generate Luau.',stale:'Source changed. Previous output cleared; compile again.',compiling:'Compiling…',ready:'Complete generated program, including required runtime helpers.',failed:'Compilation failed. Previous output cleared.',unavailable:'Compilation unavailable. Previous output cleared.',copied:'Copied entire Luau program.',copyFailed:'Copy failed. Your browser blocked clipboard access; allow copying and try again.'},ro:{copy:'Copiază tot codul Luau',empty:'Compilează pentru a genera Luau.',stale:'Sursa s-a schimbat. Rezultatul anterior a fost șters; compilează din nou.',compiling:'Se compilează…',ready:'Programul generat complet, inclusiv funcțiile auxiliare necesare.',failed:'Compilarea a eșuat. Rezultatul anterior a fost șters.',unavailable:'Compilarea nu este disponibilă. Rezultatul anterior a fost șters.',copied:'Întregul program Luau a fost copiat.',copyFailed:'Copierea a eșuat. Browserul a blocat accesul la clipboard; permite copierea și încearcă din nou.'}};
function showOutputState(state){copyLuau.textContent=outputLabels[language.value].copy;outputStatus.textContent=outputLabels[language.value][state];outputStatus.className=['failed','unavailable','copyFailed'].includes(state)?'error':'';}
outputLabels.en.manual='Edited Luau draft. Manual edits are not checked by the Nirvana compiler.';
outputLabels.ro.manual='Cod Luau editat. Modificarile manuale nu sunt verificate de compilatorul Nirvana.';
outputLabels.en.manualCopied='Edited Luau copied. Manual changes are unchecked.';
outputLabels.ro.manualCopied='Codul Luau editat a fost copiat. Modificarile manuale sunt neverificate.';
output.addEventListener('input',()=>{
 if(!compilation||compilation.source!==editor.value||compilation.language!==language.value){invalidateOutput();return;}
 compilation={...compilation,luau:output.value,manual:true};copyLuau.disabled=!compilation.luau;showOutputState('manual');
});
function invalidateOutput(state='stale'){
 compileRequest++;compilation=null;copyLuau.disabled=true;output.readOnly=true;output.value='';output.textContent='';output.hidden=true;showOutputState(state);
}
async function compile(){
 invalidateOutput('compiling');
 const id=compileRequest,source=editor.value,lang=language.value;
 try{
  const response=await fetch('/api/compile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source,language:lang})});
  const data=await response.json();
  if(id!==compileRequest||source!==editor.value||lang!==language.value)return;
  if(!response.ok||typeof data.luau!=='string'||!data.luau){
   invalidateOutput('failed');status.textContent=typeof data.error==='string'?data.error:outputLabels[lang].failed;status.className='error';return;
  }
  compilation={luau:data.luau,source,language:lang};output.textContent=data.luau;output.value=data.luau;output.readOnly=false;output.hidden=false;copyLuau.disabled=false;showOutputState('ready');status.textContent=text().check;status.className='';
 }catch(error){if(id===compileRequest){invalidateOutput('unavailable');status.textContent=outputLabels[lang].unavailable;status.className='error';}}
}
function fallbackCopy(luau){
 const active=document.activeElement,selection={start:editor.selectionStart,end:editor.selectionEnd},scroll={top:editor.scrollTop,left:editor.scrollLeft};
 const buffer=document.createElement('textarea');buffer.value=luau;buffer.readOnly=true;buffer.setAttribute('aria-label',copyLuau.textContent);buffer.style.cssText='position:fixed;top:0;left:-10000px';document.body.append(buffer);
 try{buffer.select();buffer.setSelectionRange(0,buffer.value.length);if(!document.execCommand('copy'))throw Error('Clipboard unavailable');}
 finally{buffer.remove();active?.focus({preventScroll:true});editor.setSelectionRange(selection.start,selection.end);editor.scrollTop=scroll.top;editor.scrollLeft=scroll.left;}
}
copyLuau.onclick=async()=>{
 const current=compilation;
 if(!current||current.source!==editor.value||current.language!==language.value){invalidateOutput();return;}
 try{
  if(navigator.clipboard?.writeText){try{await navigator.clipboard.writeText(current.luau);}catch(error){if(current!==compilation)return;fallbackCopy(current.luau);}}
  else fallbackCopy(current.luau);
  if(current===compilation)showOutputState(current.manual?'manualCopied':'copied');
 }catch(error){if(current===compilation)showOutputState('copyFailed');}
};
function caretRect(){
 mirror.replaceChildren(document.createTextNode(editor.value.slice(0,editor.selectionStart)));
 const marker=document.createElement('span');marker.textContent='\u200b';mirror.append(marker);
 const surface=document.querySelector('#surface').getBoundingClientRect();
 return {left:surface.left+marker.offsetLeft-editor.scrollLeft, right:surface.left+marker.offsetLeft-editor.scrollLeft+1,top:surface.top+marker.offsetTop-editor.scrollTop,bottom:surface.top+marker.offsetTop-editor.scrollTop+24};
}
function geometry(area,caret,width,height){
 const available=Math.max(0,caret.top-area.top-16),h=Math.min(height,available);
 return {left:Math.max(8,Math.min(caret.right-area.left+8,area.width-width-8)),top:Math.max(8,caret.top-area.top-h-8),width:Math.min(width,area.width-16),height:h};
}
function position(){
 if(popup.hidden)return;
 const area=frame.getBoundingClientRect(), caret=caretRect(), surface=editor.getBoundingClientRect();
 if(caret.top<surface.top||caret.bottom>surface.bottom||caret.left<surface.left||caret.left>surface.right){popup.hidden=true;return;}
 popup.style.maxHeight='220px';popup.style.height='auto';
 const box=geometry(area,caret,Math.min(330,area.width-16),Math.min(popup.scrollHeight,220));
 popup.style.left=box.left+'px';popup.style.top=box.top+'px';popup.style.width=box.width+'px';popup.style.maxHeight=box.height+'px';
 if(box.height<35)popup.hidden=true;
}
function render(){
 const currentLine=editor.value.lastIndexOf('\n',editor.selectionStart-1)+1, nextLine=editor.value.indexOf('\n',editor.selectionStart), lineEnd=nextLine<0?editor.value.length:nextLine;
 const diagnostic=result.diagnostics.find(d=>d.start<=lineEnd&&d.end>=currentLine&&['error','warning','suggestion','hint'].includes(d.severity)&&(!d.id||!dismissedAdvice.has(adviceKey(d))));
 currentAdvice=diagnostic?.id?diagnostic:null;
 problem.className=diagnostic?.severity||'';
 dismissAdvice.hidden=!currentAdvice;dismissAdvice.textContent=language.value==='ro'?'Ascunde sugestia':'Dismiss suggestion';
 const contextual=diagnostic?.id?diagnostic.corrections:[];
 result.visibleCompletions=[...result.completions,...contextual];
 const items=result.visibleCompletions;
 problem.textContent=diagnostic?.message||'';
 options.replaceChildren();selected=Math.min(selected,Math.max(0,items.length-1));
 items.forEach((item,i)=>{const button=document.createElement('button');button.textContent=item.label;button.role='option';button.id='suggestion-'+i;button.setAttribute('aria-selected',String(i===selected));button.onpointerdown=e=>e.preventDefault();button.onclick=()=>accept(i);options.append(button);});
 detail.textContent=items[selected]?.explanation||'';
 const guide=(editor.selectionEnd>editor.selectionStart||/^(arithmetic|logic|comparison|value)\./.test(result.guide?.semantic_id||''))?result.guide:(items[selected]?.kind==='suggestion'?result.guide||items[selected]?.guide:items[selected]?.guide||result.guide);guideBox.hidden=!guide;
 if(guide){if(detail.textContent===guide.description)detail.textContent='';guideTitle.textContent=guide.phrase+' · '+guide.category;guideDescription.textContent=guide.description;const ro=language.value==='ro';document.querySelector('#guideMore summary').textContent=ro?'Ghidul limbajului':'Language Guide';guideFacts.textContent=[(ro?'Alternative: ':'Alternatives: ')+guide.alternatives.join(', '),(ro?'Același înțeles: ':'Equivalent meaning: ')+guide.semantic_id,(ro?'Argumente: ':'Arguments: ')+(guide.expected_arguments||Object.keys(guide.arguments)).join(', '),(ro?'Exemplu:\n':'Example:\n')+guide.example].join('\n');}
 popup.hidden=dismissed||(!items.length&&!diagnostic&&!result.guide)||document.activeElement!==editor;
 editor.setAttribute('aria-expanded',String(!popup.hidden));editor.setAttribute('aria-controls','popup');
 if(items.length)editor.setAttribute('aria-activedescendant','suggestion-'+selected);else editor.removeAttribute('aria-activedescendant');
 if(!popup.hidden)position();
 const errors=result.diagnostics.filter(d=>d.severity==='error');status.textContent=errors[0]?.message||(result.diagnostics.some(d=>d.severity==='hint')?text().incomplete:text().valid);status.className=errors.length?'error':'';
 highlights.replaceChildren();let offset=0;
 for(const d of result.diagnostics.filter(d=>['error','warning','suggestion'].includes(d.severity)&&(!d.id||!dismissedAdvice.has(adviceKey(d)))).sort((a,b)=>a.start-b.start)){if(d.start<offset)continue;highlights.append(document.createTextNode(editor.value.slice(offset,d.start)));const mark=document.createElement('mark');mark.className=d.severity;mark.textContent=editor.value.slice(d.start,Math.max(d.start+1,d.end));highlights.append(mark);offset=Math.max(d.start+1,d.end);}
 highlights.append(document.createTextNode(editor.value.slice(offset)+'\n'));syncScroll();
}
let analysisFlight=null;
function update(){
 clearTimeout(timer);
 const key=JSON.stringify([editor.value,editor.selectionStart,editor.selectionEnd,language.value]);
 if(analysisFlight?.key===key)return analysisFlight.promise;
 const id=++request, source=editor.value, cursor=editor.selectionStart, selectionEnd=editor.selectionEnd, lang=language.value;
 const promise=(async()=>{
 try{const response=await fetch('/api/assist',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source,cursor,selectionEnd,language:lang})});if(!response.ok)throw Error('Assistance failed');const data=await response.json();if(id!==request||source!==editor.value||cursor!==editor.selectionStart||selectionEnd!==editor.selectionEnd||lang!==language.value)return;result=data;selected=0;render();}
 catch(error){if(id===request){popup.hidden=true;status.textContent=text().failed;status.className='error';}}
 finally{if(analysisFlight?.id===id)analysisFlight=null;}
 })();analysisFlight={key,id,promise};return promise;
}
function schedule(){clearTimeout(timer);timer=setTimeout(update,70);}
function accept(index=selected){
 const item=(result.visibleCompletions||result.completions)[index];if(!item)return;
 const previous={value:editor.value,start:editor.selectionStart,end:editor.selectionEnd};editor.focus();editor.setSelectionRange(item.start,item.end);
 if(!document.execCommand('insertText',false,item.insert_text)){editor.setRangeText(item.insert_text,item.start,item.end,'end');fallbackUndo.push(previous);}
 invalidateOutput();dismissed=true;popup.hidden=true;schedule();
}
function indent(outdent){
 const value=editor.value,start=editor.selectionStart,end=editor.selectionEnd;
 const width=parseInt(getComputedStyle(editor).tabSize,10)||4,spaces=' '.repeat(width);
 let from=start,to=end,replacement=spaces,selectionStart=start+width,selectionEnd=selectionStart;
 if(outdent||start!==end){
  from=start===0?0:value.lastIndexOf('\n',start-1)+1;
  const last=end>start&&value[end-1]==='\n'?end-1:end;
  to=value.indexOf('\n',last);if(to<0)to=value.length;
  const block=value.slice(from,to),prefix=new RegExp('^(?: {1,'+width+'}|\\t)');
  replacement=block.split('\n').map(line=>outdent?line.replace(prefix,''):spaces+line).join('\n');
  if(replacement===block)return;
  selectionStart=start===end?Math.max(from,start-(block.length-replacement.length)):from;
  selectionEnd=start===end?selectionStart:from+replacement.length;
 }
 const previous={value,start,end},direction=editor.selectionDirection;
 editor.setSelectionRange(from,to);
 if(!document.execCommand('insertText',false,replacement)){editor.setRangeText(replacement,from,to,'end');fallbackUndo.push(previous);}
 editor.setSelectionRange(selectionStart,selectionEnd,direction);
 invalidateOutput();dismissed=true;popup.hidden=true;schedule();
}
function syncScroll(){highlights.scrollTop=editor.scrollTop;highlights.scrollLeft=editor.scrollLeft;}
editor.addEventListener('input',()=>{invalidateOutput();dismissed=false;schedule();});
editor.addEventListener('keydown',event=>{
 if(event.key==='Escape'){if(currentAdvice)dismissedAdvice.add(adviceKey(currentAdvice));dismissed=true;popup.hidden=true;event.preventDefault();return;}
 if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='z'&&fallbackUndo.length){event.preventDefault();const old=fallbackUndo.pop();editor.value=old.value;editor.setSelectionRange(old.start,old.end);invalidateOutput();dismissed=true;schedule();return;}
 if(event.key==='Tab'){event.preventDefault();indent(event.shiftKey);return;}
 if(!popup.hidden&&(result.visibleCompletions||result.completions).length){if(event.key==='ArrowDown'||event.key==='ArrowUp'){event.preventDefault();selected=(selected+(event.key==='ArrowDown'?1:-1)+(result.visibleCompletions||result.completions).length)%(result.visibleCompletions||result.completions).length;render();options.children[selected]?.scrollIntoView({block:'nearest'});return;}if(event.key==='Enter'){event.preventDefault();accept();return;}}
});
editor.addEventListener('keyup',event=>{if(['ArrowLeft','ArrowRight','Home','End','PageUp','PageDown'].includes(event.key)||popup.hidden&&['ArrowUp','ArrowDown'].includes(event.key)){dismissed=false;schedule();}});
editor.addEventListener('click',()=>{dismissed=false;schedule();});editor.addEventListener('focus',schedule);editor.addEventListener('blur',()=>{popup.hidden=true;});editor.addEventListener('scroll',()=>{syncScroll();position();});window.addEventListener('resize',position);
document.addEventListener('selectionchange',()=>{if(document.activeElement===editor)schedule();});
language.addEventListener('change',()=>{invalidateOutput();const ro=language.value==='ro';document.documentElement.lang=language.value;document.querySelector('#note').textContent=text().note;document.querySelector('#example').textContent=text().example;document.querySelector('#compile').textContent=text().compile;document.querySelector('#languageLabel').textContent=ro?'Limbă':'Language';document.querySelector('#subtitle').textContent=ro?'Demonstrație de editor local · Engleză și română':'Local editor demonstration · English & Romanian';document.querySelector('#privacy').textContent=ro?'Offline · Fără servicii AI · Codul rămâne pe acest calculator':'Offline · No AI services · Source stays on this computer';editor.setAttribute('aria-label',ro?'Cod sursă Nirvana':'Nirvana source code');popup.setAttribute('aria-label',ro?'Sugestii':'Suggestions');dismissed=false;schedule();});
const exampleKind=document.querySelector('#exampleKind');
function localizeExamples(){const ro=language.value==='ro';exampleKind.setAttribute('aria-label',ro?'Exemplu de program':'Example program');exampleKind.options[0].textContent=ro?'Bazele limbajului':'Language basics';exampleKind.options[1].textContent=ro?'Buton interactiv de scor':'Interactive Score Button';exampleKind.options[2].textContent=ro?'Functii si sisteme interactive':'Functions & interactive systems';}
language.addEventListener('change',localizeExamples);exampleKind.addEventListener('change',()=>invalidateOutput());localizeExamples();
document.querySelector('#example').onclick=async()=>{invalidateOutput();const lang=language.value,kind=exampleKind.value,id=compileRequest;try{const response=await fetch('/api/example?kind='+kind+'&language='+lang);if(!response.ok)throw Error('Example unavailable');const data=await response.json();if(id!==compileRequest||lang!==language.value||kind!==exampleKind.value)return;editor.value=data.source;invalidateOutput();editor.focus();editor.setSelectionRange(0,0);dismissed=false;update();}catch(error){if(id===compileRequest)showOutputState('unavailable');}};
document.querySelector('#compile').onclick=compile;
dismissAdvice.onpointerdown=e=>e.preventDefault();dismissAdvice.onclick=()=>{if(currentAdvice)dismissedAdvice.add(adviceKey(currentAdvice));render();};
document.querySelector('#guideMore').ontoggle=position;
guideBox.onpointerdown=e=>e.preventDefault();
window.NirvanaEditor={update,caretRect,geometry,accept,get result(){return result;}};
document.querySelector('#example').click();
