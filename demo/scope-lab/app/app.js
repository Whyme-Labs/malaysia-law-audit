"use strict";
const D=window.LAW_DEMO, src=D.source, $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const clone=a=>a.map(v=>v.slice()), eq=(a,b)=>a[0]===b[0]&&a[1]===b[1], before=src.observations[0].counts, after=src.observations[1].counts;
function E(t){return String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
const pair=v=>'<span class="pair">'+E(v[0])+ '<i>/</i>' +E(v[1])+'</span>';
const names=["The problem","Source trace","Replay lab","Formal proof","Release gate"];
let current=0, currentMode='scoped', selectedProof='global';
function go(i, record=true){
 i=Math.max(0,Math.min(4,i));current=i;
 $$('[data-screen]').forEach(el=>el.hidden=Number(el.dataset.screen)!==i);
 $$('.step').forEach(el=>{const active=Number(el.dataset.step)===i;el.classList.toggle('active',active); if(active)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current')});
 $('#pagination').textContent='0'+(i+1)+' / 05';
 if(record && history.replaceState){try{history.replaceState(null,'','#'+['story','source','replay','proof','release'][i])}catch(e){/* file:// may restrict history; navigation still works offline */}}
 window.scrollTo(0,0);
 if(record)$('#main').focus({preventScroll:true});
}
$$('[data-step]').forEach(b=>b.addEventListener('click',()=>go(Number(b.dataset.step))));
$$('[data-next]').forEach(b=>b.addEventListener('click',()=>go(Number(b.dataset.next))));
$('.brand').addEventListener('click',e=>{e.preventDefault();go(0)});
const heroRows=before.map((v,i)=>'<div class="hero-row '+(i===0?'target':'')+'"><span class="row-key">('+String(i+1)+')</span><div><strong>'+(v[0]?'an operator':'No recorded phrase')+'</strong><small>'+v[0]+' old / '+v[1]+' new</small></div><span class="row-tag '+(i?'out':'')+'">'+(i===0?'EDIT TARGET':'OUTSIDE')+'</span></div>').join('');
$('#heroRows').innerHTML=heroRows;
const docs=[
 {title:'Act 764 · s16',subtitle:'Insertion event · pages 13–14',role:'ENACTING TEXT OBSERVATION',description:'The insertion record identifies s110C in Act 53; the pinned four-subsection observation records one old-phrase occurrence in each of (1), (2) and (3). It is not a historical snapshot.',kv:[['Published',src.insert.source.published],['Section', 's16 (operation page 13)'],['Observed pages','13, 14'],['Counts (old/new)',before.map(a=>a.join('/')).join('  ·  ')],['Authority','AGC-hosted English text; not authenticated Gazette'],['PDF bytes','No retained byte hash']],url:src.insert.source.url},
 {title:'Act 785 · s21',subtitle:'Scoped substitution · page 24',role:'RECORDED EDIT / EXACT SCOPE',description:'The source manifest records a substitution of the old phrase by the new phrase only within Act 53 s110C(1). This is an edit candidate, not evidence that the edit was legally operative.',kv:[['Published',src.edit.source.published],['Operation page','24'],['Target','Act 53 · 110C · subsection 1'],['Old phrase',src.edit.old_words],['New phrase',src.edit.new_words],['PDF bytes','No retained byte hash']],url:src.edit.source.url},
 ...src.observations.slice(1).map((o,i)=>({title:i===0?'Act 53 · Nov 2023':'Act 53 · Jan 2026',subtitle:'Updated text · '+o.pages.map(x=>'p'+x).join(', '),role:'DATED UPDATED TEXT OBSERVATION',description:'A manual page-image observation of the same four subsection counts. The old phrase remains in (2) and (3); both online updated texts explicitly disclaim authenticity.',kv:[['As at',o.as_at],['Page locators',o.pages.join(', ')+'; cover p1'],['Counts (old/new)',o.counts.map(a=>a.join('/')).join('  ·  ')],['Authority','Updated text; not authentic text'],['PDF bytes','Not byte-authenticated']],url:o.url}))
];
function sourceCard(i){$$('.source-card').forEach((el,j)=>{el.classList.toggle('active',j===i);el.setAttribute('aria-pressed',String(j===i))});const o=docs[i];
 $('#sourceDetail').innerHTML='<div class="eyebrow">'+E(o.role)+'</div><h2>'+E(o.title)+'</h2><p>'+E(o.description)+'</p><dl>'+o.kv.map(([k,v])=>'<dt>'+E(k)+'</dt><dd>'+E(v)+'</dd>').join('')+'</dl><a href="'+E(o.url)+'" target="_blank" rel="noreferrer">Publisher / host source ↗</a>';
}
$('#sourceCards').innerHTML=docs.map((o,i)=>'<button class="source-card" data-doc="'+i+'" aria-pressed="false"><span class="doc-icon" aria-hidden="true">0'+(i+1)+'</span><div><b>'+E(o.title)+'</b><small>'+E(o.subtitle)+'</small></div><span class="inspect">↗</span></button>').join('');
$$('[data-doc]').forEach(b=>b.addEventListener('click',()=>sourceCard(Number(b.dataset.doc))));
sourceCard(0);
function project(rows,scope){
 if(!rows[scope])return {status:'missing_scope',rows:clone(rows)};
 const [old,newer]=rows[scope];
 if(old!==1)return {status:old===0?'missing_anchor':'ambiguous_anchor',rows:clone(rows)};
 const out=clone(rows);out[scope]=[0,newer+1];return {status:'applied',rows:out};
}
const modeInfo={
 scoped:{title:'MATCH',symbol:'✓',description:'Only subsection (1) changes. The two sibling occurrences remain. Both dated observations agree with this projected count vector.',proof:'observed_2023 / observed_2026',tab:'scope'},
 global:{title:'MISMATCH',symbol:'×',description:'A whole-section replacement changes all three occurrences. Two sibling rows now disagree with both page observations.',proof:'global_mutant_detected',tab:'global'},
 wrong:{title:'MISMATCH',symbol:'×',description:'The edit is applied to subsection (2), leaving the recorded target (1) unchanged. The wrong-scope mutant disagrees with two rows.',proof:'wrong_scope_detected',tab:'wrong'},
 omission:{title:'MISMATCH',symbol:'×',description:'The edit is omitted. The recorded target remains unchanged, so one row disagrees with both observations.',proof:'omission_detected',tab:'omit'},
 repeat:{title:'REFUSED',symbol:'!',description:'The first edit removed the sole old-phrase anchor in (1). The second edit finds zero matches and returns an unchanged state. It is not counted as another successful edit.',proof:'replay_rejected',tab:'repeat'}
};
function evaluate(mode){
 let r=project(before,0);
 if(mode==='global')return {status:'applied',rows:before.map(v=>[0,v[0]+v[1]])};
 if(mode==='wrong')return project(before,1);
 if(mode==='omission')return {status:'omitted',rows:clone(before)};
 if(mode==='repeat')return project(r.rows,0);
 return r;
}
function runMode(mode){currentMode=mode;const r=evaluate(mode), info=modeInfo[mode], matches=r.rows.filter((v,i)=>eq(v,after[i])).length;
 $$('.mode').forEach(el=>{let a=el.dataset.mode===mode;el.classList.toggle('active',a);el.setAttribute('aria-pressed',String(a))});
 $('#compareRows').innerHTML=before.map((v,i)=>{let match=eq(r.rows[i],after[i]);return '<tr class="'+(match?'match':'mismatch')+' '+(i===0?'target':'')+'"><td>('+String(i+1)+') '+(i===0?'<span class="pill pass">TARGET</span>':'')+'</td><td>'+pair(v)+'</td><td class="candidate">'+pair(r.rows[i])+'</td><td>'+pair(after[i])+'</td><td class="check">'+(match?'✓ Match':'× Differs')+'</td></tr>'}).join('');
 $('#resultBox').classList.toggle('warn',info.title!=='MATCH');$('#resultSymbol').textContent=info.symbol;$('#resultTitle').textContent=info.title;
 $('#resultCount').textContent=mode==='repeat'?'0 old anchors · no second edit':matches+'/4 rows match';
 $('#resultText').textContent=info.description;$('#resultProof').textContent='Lean theorem: '+info.proof;
}
$$('.mode').forEach(b=>b.addEventListener('click',()=>runMode(b.dataset.mode)));
runMode('scoped');
const defs=[
 {key:'scope',label:'Correct scope',theorem:'observed_2023',more:['observed_2026','preserves_siblings'],explain:'The two observed count vectors equal the projection for the recorded target. The separate sibling-preservation identity holds for the first row of the modeled list. It is not proof that arbitrary natural-language tokenization or Python code is correct.'},
 {key:'global',label:'Global mutant',theorem:'global_mutant_detected',explain:'A global substitution transforms every pair. Lean checks the resulting finite vector is not the observed 2023 vector.'},
 {key:'wrong',label:'Wrong scope',theorem:'wrong_scope_detected',explain:'The finite count edit at index 1 corresponds to subsection (2). Lean proves that wrong-scope projection differs from the observed vector.'},
 {key:'omit',label:'Omission',theorem:'omission_detected',explain:'The source-derived recorded before vector differs from the retained observed 2023 vector. No-edit is a detectable mutant.'},
 {key:'repeat',label:'Double edit',theorem:'replay_rejected',explain:'After the first modeled edit, the old phrase count in the target is zero. The repeated count edit is rejected (none).'},
 {key:'anchor',label:'Unique anchor',theorem:'repeated_anchor',more:['missing_anchor','scope_boundary'],explain:'Token IDs 0=an, 1=operator, 2=a, 3=takaful, 4=other. Multiple occurrences, missing contiguous phrase or a phrase split across scopes are rejected as none in the finite token model.'}
];
function extract(name){
 const start=D.proof.indexOf('theorem '+name+' '), colonStart=D.proof.indexOf('theorem '+name+':');
 const a=start>=0?start:colonStart;
 if(a<0)throw new Error('Theorem not found '+name);
 const tail=D.proof.slice(a);const m=tail.match(/\n(?=theorem |end )/);
 // split at blank line or next theorem, whichever comes first
 let end=m?m.index:tail.length;const blank=tail.indexOf('\n\n');if(blank>=0)end=Math.min(end,blank);
 return tail.slice(0,end).trim();
}
function pickProof(key){selectedProof=key;const d=defs.find(t=>t.key===key);$$('[data-proof]').forEach(b=>{let active=b.dataset.proof===key;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active))});
 let prefix=d.key==='anchor'?'-- Token controls from the pinned source\n':'-- Concrete source-derived count vectors / invariant\n';
 let c=[d.theorem,...(d.more||[])].map(extract).join('\n\n');
 $('#proofCode').textContent=prefix+c;$('#proofExplain').textContent=d.explain;
}
$('#proofTabs').innerHTML=defs.map(o=>'<button data-proof="'+o.key+'" aria-pressed="false">'+E(o.label)+'</button>').join('');
$$('[data-proof]').forEach(b=>b.addEventListener('click',()=>pickProof(b.dataset.proof)));
pickProof('global');
$('#seeProof').addEventListener('click',()=>{pickProof(modeInfo[currentMode].tab);go(3)});
const labels={applied:'Applied',missing_anchor:'Missing anchor',ambiguous_anchor:'Ambiguous anchor',missing_scope:'Missing scope'};
$('#testBars').innerHTML=Object.entries(D.status_counts).map(([k,v])=>'<div class="bar-row"><span>'+E(labels[k])+'</span><b>'+v.toLocaleString('en-US')+'</b><div class="meter"><i style="width:'+Math.max(.6,100*v/D.bounded_synthetic_cases)+'%"></i></div></div>').join('');
const tokenFixtures={unique:{target:['x','an','operator','x'],sibling:['an','operator']},ambiguous:{target:['an','operator','an','operator'],sibling:['an','operator']},missing:{target:['an','operators'],sibling:['an','operator']},split:{target:['an'],sibling:['operator']},scope:{target:null,sibling:['an','operator']}};
function exactTokens(f){
 if(f.target===null)return {status:'missing_scope',state:f};
 let hits=[];for(let i=0;i<f.target.length-1;i++)if(f.target[i]==='an'&&f.target[i+1]==='operator')hits.push(i);
 if(hits.length!==1)return {status:hits.length===0?'missing_anchor':'ambiguous_anchor',state:f};
 const i=hits[0];return {status:'applied',state:{target:[...f.target.slice(0,i),'a','takaful','operator',...f.target.slice(i+2)],sibling:f.sibling.slice()}}
}
function tokenRun(){const f=tokenFixtures[$('#tokenCase').value],res=exactTokens(f),r=res.state;
 const show=arr=>arr===null?'<span class="token">Absent scope</span>':arr.map(x=>'<span class="token '+(x==='takaful'?'new':'')+'">'+E(x)+'</span>').join('');
 $('#tokenRows').innerHTML='<div class="token-row"><span>BEFORE (1)</span>'+show(f.target)+'</div><div class="token-row"><span>AFTER (1)</span>'+show(r.target)+'</div><div class="token-row"><span>SIBLING (2)</span>'+show(r.sibling)+'</div>';
 const status={applied:'Applied · one exact match; sibling preserved',missing_scope:'Refused · target absent; no state change',missing_anchor:'Refused · zero exact matches; no state change',ambiguous_anchor:'Refused · two exact matches; no state change'};
 $('#tokenResult').classList.toggle('warn',res.status!=='applied');$('#tokenResult').textContent=status[res.status];
}
$('#tokenCase').addEventListener('change',tokenRun);tokenRun();
const start=['story','source','replay','proof','release'].indexOf(location.hash.slice(1));go(start<0?0:start,false);
window.LAW_DEMO_TEST={evaluate,exactTokens,project,extract};
