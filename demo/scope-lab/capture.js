"use strict";
const canvas=document.querySelector('#video'),ctx=canvas.getContext('2d'),status=document.querySelector('#status'),frame=document.querySelector('#app');
const W=1920,H=1080,VW=1440,VH=1000, $=s=>frame.contentDocument.querySelector(s);
const C={ink:'#102923',deep:'#10251e',panel:'#183a2c',panel2:'#234839',lime:'#dafa79',cream:'#f4f5ed',muted:'#9fc7b3',amber:'#ffd28f',edge:'#4d735e',paper:'#edf0e9'};
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)), lerp=(a,b,t)=>a+(b-a)*t;
const ease=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
const spring=t=>{t=clamp(t,0,1);return 1-Math.pow(1-t,3)*Math.cos(6*t)};
const wait=ms=>new Promise(r=>setTimeout(r,Math.max(0,ms)));
let css,source=null,prev=null,snapTime=-5000,fullH=VH,cam={x:720,y:490,s:.89,stage:[56,220,1335,780]},cursor=[1210,420],pulse=-9999,target=null,startTime=0,chapterStart=0,chapter=0,headline=[],metric='',metricLabel='',copy=[],tone='green',actions=[],frames=0;
let ended=false;
const baseStage=[56,220,1335,780];
function rect(sel){let e=$(sel);if(!e||e.closest('[hidden]'))throw Error('Missing visible '+sel);const b=e.getBoundingClientRect();return{x:b.x+frame.contentWindow.scrollX,y:b.y+frame.contentWindow.scrollY,w:b.width,h:b.height};}
async function snapshot(){
 const d=frame.contentDocument;
 fullH=Math.max(VH,Math.ceil(d.documentElement.scrollHeight));
 const ns='http://www.w3.org/1999/xhtml',root=d.createElementNS(ns,'div');
 root.setAttribute('style','width:1440px;height:'+fullH+'px;overflow:hidden;margin:0;background:#f3f3ec');
 const st=d.createElementNS(ns,'style');
 st.textContent=css+'\n.capturebody{margin:0;background:#f3f3ec;color:#132421;font:15px/1.45 Inter,Arial,sans-serif;width:1440px;min-height:1000px}.capturebody .top{position:relative;top:0;height:77px}.capturebody .frame{min-height:923px}.capturebody .rail{position:relative;top:0;height:923px}.capturebody .screen:not([hidden]){min-height:817px;animation:none!important}.capturebody button,.capturebody a{outline:none!important}.capturebody main{outline:none!important}.capturebody *{transition:none!important;animation:none!important}';
 root.append(st);const body=d.createElementNS(ns,'div');body.className='capturebody';body.innerHTML=d.querySelector('header.top').outerHTML+d.querySelector('.frame').outerHTML;
 const select=body.querySelector('select');if(select)for(const option of select.options){option.removeAttribute('selected');if(option.value===d.querySelector('#tokenCase').value)option.setAttribute('selected','selected');}
 root.append(body);
 const xml=new XMLSerializer().serializeToString(root);
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="'+fullH+'"><foreignObject width="1440" height="'+fullH+'">'+xml+'</foreignObject></svg>';
 const im=new Image();im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);await im.decode();prev=source;source={image:im,w:VW,h:fullH};snapTime=performance.now();
}
function animate(ms,fn){return new Promise(resolve=>{let start=performance.now();function step(now){const p=clamp((now-start)/ms,0,1);fn(ease(p));if(p<1)requestAnimationFrame(step);else resolve()}requestAnimationFrame(step)})}
function getCamera(center,s,stage){const[xx,yy,ww,hh]=stage;const sw=VW*s,sh=fullH*s;let x=xx+ww/2-center[0]*s,y=yy+hh/2-center[1]*s;
 x=sw<ww?xx+(ww-sw)/2:clamp(x,xx+ww-sw,xx);y=sh<hh?yy+(hh-sh)/2:clamp(y,yy+hh-sh,yy);
 return{x,y,s,stage};
}
function rr(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);return ctx}
function txt(t,x,y,size,color=C.cream,weight=500,font='Arial'){ctx.font=weight+' '+size+'px '+font;ctx.fillStyle=color;ctx.fillText(t,x,y)}
function lines(t,x,y,max,size,color=C.cream,weight=500,leading=1.2){
 ctx.font=weight+' '+size+'px Arial';let chunks=String(t).split(' '),line='';
 for(let w of chunks){let next=line?line+' '+w:w;if(ctx.measureText(next).width>max&&line){txt(line,x,y,size,color,weight);y+=size*leading;line=w}else line=next}
 if(line){txt(line,x,y,size,color,weight);y+=size*leading}return y;
}
function headlineDraw(now){
 const t=Math.max(0,(now-chapterStart)/1000);
 let size=92;ctx.font='800 '+size+'px Arial';let width=headline.reduce((n,[w])=>n+ctx.measureText(w).width,0)+(headline.length-1)*23;
 if(width>1780)size=Math.max(58,size*1780/width);
 ctx.font='800 '+size+'px Arial';
 let x=58;
 headline.forEach(([word,color],i)=>{let p=clamp((t-.075*i)/.62,0,1),e=spring(p);ctx.save();ctx.globalAlpha=Math.min(1,p*3);txt(word,x,162+36*(1-e),size,color,800);ctx.restore();x+=ctx.measureText(word).width+size*.25});
}
function place(src,c,alpha=1){if(!src)return;ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(src.image,c.x,c.y,src.w*c.s,src.h*c.s);ctx.restore()}
function draw(now){
 frames++;
 ctx.fillStyle=C.ink;ctx.fillRect(0,0,W,H);
 // restrained atmospheric background, entirely original canvas graphic
 const g=ctx.createLinearGradient(0,0,W,H);g.addColorStop(0,'#0d251e');g.addColorStop(1,'#1b3b2d');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 ctx.strokeStyle='#375548';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(56,69);ctx.lineTo(1864,69);ctx.stroke();
 ctx.fillStyle=C.panel2;rr(56,20,30,30,7).fill();txt('§',62,44,26,C.lime,700,'Georgia');
 txt('MALAYSIA LAW AUDIT',100,42,19,C.cream,800);
 txt('FORMAL EVIDENCE LAB  /  CASE 036',349,42,16,C.muted,650,'monospace');
 txt('PINNED MAIN  e3801a5c',1580,42,15,C.muted,650,'monospace');
 headlineDraw(now);
 const c=getCamera([cam.x,cam.y],cam.s,cam.stage),[sx,sy,sw,sh]=cam.stage;
 ctx.save();ctx.shadowColor='rgba(0,0,0,.35)';ctx.shadowBlur=23;ctx.shadowOffsetY=10;ctx.fillStyle='#dfe8dc';rr(sx,sy,sw,sh,17).fill();ctx.restore();
 ctx.save();rr(sx,sy,sw,sh,17).clip();ctx.fillStyle=C.paper;ctx.fillRect(sx,sy,sw,sh);
 const f=ease((now-snapTime)/250);
 if(prev&&f<1)place(prev,c,1);
 place(source,c,f);
 // highlight actual DOM region in this same moving viewport
 if(target){const b={x:c.x+target.x*c.s,y:c.y+target.y*c.s,w:target.w*c.s,h:target.h*c.s},m=4+Math.sin(now/250)*1.5;ctx.strokeStyle=tone==='amber'?'#e1a852':'#61a347';ctx.shadowColor=tone==='amber'?'#e8b657':'#98db6f';ctx.shadowBlur=12;ctx.lineWidth=4;rr(b.x-m,b.y-m,b.w+2*m,b.h+2*m,10).stroke();ctx.shadowBlur=0}
 const px=c.x+cursor[0]*c.s,py=c.y+cursor[1]*c.s,dt=now-pulse;
 if(dt<750&&dt>=0){ctx.strokeStyle='rgba(71,135,69,'+(1-dt/750)+')';ctx.lineWidth=6;ctx.beginPath();ctx.arc(px,py,15+dt*.035,0,2*Math.PI);ctx.stroke()}
 // motion cursor: outline remains visible on both light and dark cards
 ctx.save();ctx.translate(px,py);ctx.shadowColor='#112c25';ctx.shadowBlur=6;ctx.fillStyle='#fff';ctx.strokeStyle='#1d402e';ctx.lineWidth=2.5;ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(0,27);ctx.lineTo(8,20);ctx.lineTo(15,33);ctx.lineTo(21,30);ctx.lineTo(14,18);ctx.lineTo(25,16);ctx.closePath();ctx.fill();ctx.stroke();ctx.restore();ctx.restore();
 // Kinetic explanatory column follows the viewport's morph: never obscures evidence.
 let px0=sx+sw+26,pw=1864-px0,py0=sy;
 ctx.fillStyle='#173b2c';rr(px0,py0,pw,sh,16).fill();ctx.strokeStyle='#4d7761';ctx.lineWidth=1.5;rr(px0,py0,pw,sh,16).stroke();
 const tt=(now-chapterStart)/1000,accent=tone==='amber'?C.amber:C.lime,pp=ease(tt/.55);
 ctx.save();ctx.globalAlpha=pp;let oy=18*(1-pp);txt('CHAPTER '+String(chapter).padStart(2,'0'),px0+23,py0+35+oy,17,C.muted,700,'monospace');
 let msize=metric.length>9?46:metric.length>5?62:80;ctx.font='800 '+msize+'px Arial';let mw=ctx.measureText(metric).width;if(mw>pw-48)msize*= (pw-48)/mw;
 txt(metric,px0+22,py0+143+oy,msize,accent,800);let y0=lines(metricLabel,px0+23,py0+190+oy,pw-46,26,C.cream,760,1.13)+21;
 ctx.strokeStyle='#436552';ctx.beginPath();ctx.moveTo(px0+23,y0);ctx.lineTo(px0+pw-23,y0);ctx.stroke();y0+=43;
 copy.forEach((item,i)=>{let p=ease((tt-.37-i*.22)/.45);ctx.save();ctx.globalAlpha=p;let off=(1-p)*12;ctx.fillStyle=i===0?accent:'#71a484';rr(px0+22,y0-19+off,7,22,3).fill();y0=lines(item,px0+42,y0+off,pw-63,23,C.cream,550,1.33)+25;ctx.restore()});
 ctx.restore();
 // Footer: ongoing progress, explicit scope limitation maintained throughout
 ctx.fillStyle='#406653';ctx.fillRect(56,1030,1808,3);ctx.fillStyle=C.lime;ctx.fillRect(56,1030,1808*clamp((now-startTime)/90000,0,1),3);
 txt('PRIVATE RESEARCH  •  NOT A CURRENT-LAW DETERMINATION',56,1064,16,C.muted,600,'monospace');
 txt('SOURCE → MODEL → PROOF → REVIEW',1512,1064,15,C.muted,600,'monospace');
}
function setChapter(n,words,m,label,items,style='green'){
 chapter=n;headline=words.map((w,i)=>Array.isArray(w)?w:[w,i?C.lime:C.cream]);metric=m;metricLabel=label;copy=items;tone=style;chapterStart=performance.now();status.textContent='Recording chapter '+n+' / '+headline.map(x=>x[0]).join(' ');actions.push({type:'chapter',chapter:n,title:headline.map(x=>x[0]).join(' '),t:(chapterStart-startTime)/1000});
}
function chooseStage(kind){return {wide:[56,220,1335,780],matrix:[56,220,1394,780],source:[56,220,1350,780],proof:[56,220,1430,780],hold:[56,220,1340,780]}[kind]||baseStage}
async function pan(center,z=1,kind='wide',ms=930){const a={...cam,stage:cam.stage.slice()},b=chooseStage(kind);await animate(ms,p=>{cam={x:lerp(a.x,center[0],p),y:lerp(a.y,center[1],p),s:lerp(a.s,z,p),stage:a.stage.map((v,i)=>lerp(v,b[i],p))}})}
async function focus(sel,z,kind,ms=920){const r=rect(sel);let b=chooseStage(kind);const maxZ=Math.min((b[2]-65)/Math.max(1,r.w),(b[3]-65)/Math.max(1,r.h));z=Math.max(.83,Math.min(z,maxZ));target=null;await pan([r.x+r.w/2,r.y+r.h/2],z,kind,ms);target=rect(sel)}
async function wide(kind='wide',ms=750){target=null;await pan([720,480],.88,kind,ms)}
async function click(sel,expected,scope=''){
 let b=rect(sel);target=null;const a=cursor.slice(),end=[b.x+b.w/2,b.y+b.h/2],view=chooseStage('wide'),cc={...cam,stage:cam.stage.slice()};
 // Pull the viewport back smoothly as the cursor moves onto the actual control.
 await animate(700,p=>{cursor=[lerp(a[0],end[0],p),lerp(a[1],end[1],p)];cam={x:lerp(cc.x,720,p),y:lerp(cc.y,490,p),s:lerp(cc.s,.9,p),stage:cc.stage.map((v,i)=>lerp(v,view[i],p))}});
 pulse=performance.now();$(sel).click();await wait(420);frame.contentWindow.scrollTo(0,0);await snapshot();
 let observed=scope?$(scope).textContent:frame.contentDocument.querySelector('.screen:not([hidden])').innerText;
 if(expected&&!observed.includes(expected))throw Error(sel+' expected '+expected+' actual '+observed.slice(0,80));
 actions.push({type:'click',selector:sel,expected,observed:scope?observed.trim().slice(0,200):expected,t:(performance.now()-startTime)/1000});return observed;
}
async function selectToken(k,expected){
 const e=$('#tokenCase'),r=rect('#tokenCase');target=null;const a=cursor.slice(),end=[r.x+r.w/2,r.y+r.h/2],c0={...cam,stage:cam.stage.slice()};
 await animate(700,p=>{cursor=[lerp(a[0],end[0],p),lerp(a[1],end[1],p)];cam={x:lerp(c0.x,r.x+r.w/2,p),y:lerp(c0.y,r.y+r.h/2,p),s:lerp(c0.s,.95,p),stage:c0.stage}});pulse=performance.now();
 e.value=k;e.dispatchEvent(new Event('change',{bubbles:true}));await wait(150);await snapshot();const actual=$('#tokenResult').textContent;if(!actual.includes(expected))throw Error('token fixture '+k+' expected '+expected);
 actions.push({type:'select',selector:'#tokenCase',value:k,expected,observed:actual,t:(performance.now()-startTime)/1000});
}
async function at(s){await wait(startTime+s*1000-performance.now())}
async function part1(){
 setChapter(1,[['THREE',C.cream],['MATCHES.',C.lime]],'3','identical phrase occurrences',['The same old phrase appears in subsections (1), (2) and (3).','A plain text search sees a pattern, not an amendment scope.']);
 await focus('#heroRows',1.35,'matrix',1050);
 await at(5);setChapter(2,[['ONE',C.lime],['RECORDED',C.cream],['TARGET.',C.cream]],'1','subsection to edit',['Recorded target: Act 53 s110C(1).','Subsections (2) and (3) are outside the recorded edit.']);
 await focus('#heroRows .target',1.72,'matrix');
 await at(9.2);
 setChapter(3,[['TRACE',C.cream],['THE',C.cream],['SOURCE.',C.lime]],'s16','Act 764 insertion',['The recorded source pages contain four subsection counts.','Manual page observations, not authenticated PDF bytes.']);
 await click('[data-next="1"]','Follow the evidence.');await focus('#sourceDetail',1.36,'source');
 await at(14.6);
 setChapter(4,[['EXACT',C.cream],['EDIT',C.lime],['ADDRESS.',C.cream]],'s21','Act 785 substitution',['Target: s110C(1), page 24.','Old phrase → new phrase, restricted to the recorded target.']);
 await click('[data-doc="1"]','Act 785 · s21','#sourceDetail h2');await focus('#sourceDetail',1.46,'source');
 await at(20.4);
 setChapter(5,[['TWO',C.lime],['DATED',C.cream],['OBSERVATIONS.',C.cream]],'2','matching count vectors',['2023 p350 and 2026 pp374–375.','Both record the old phrase retained in (2) and (3).']);
 await click('[data-doc="2"]','Nov 2023','#sourceDetail h2');await focus('#sourceDetail',1.2,'source');await wait(1450);await click('[data-doc="3"]','Jan 2026','#sourceDetail h2');await focus('#sourceDetail',1.2,'source');
 await at(27.6);
}
async function part2(){
 await at(27.6);
 setChapter(6,[['REPLAY',C.cream],['THE',C.cream],['SCOPE.',C.lime]],'4/4','rows match',['The modeled edit changes only the first row.','Both retained observations match; this is a live finite count projection.']);
 await click('[data-next="2"]','Change the rule.');await click('[data-mode="scoped"]','MATCH','#resultTitle');await focus('.lab-main',1.37,'matrix');
 await at(35.4);
 setChapter(7,[['TRY',C.cream],['TO',C.cream],['BREAK',C.amber],['IT.',C.cream]],'2/4','global replacement matches',['Replace every old phrase and two sibling rows now differ.','This is a real counterexample in the recorded count model.'],'amber');
 await click('[data-mode="global"]','MISMATCH','#resultTitle');await focus('#compareRows',1.55,'matrix');
 await at(42.6);
 setChapter(8,[['WRONG',C.amber],['SCOPE.',C.cream]],'2/4','wrong subsection matches',['Editing subsection (2) does not preserve the recorded target.','Two rows disagree, even though the text replacement is valid.'],'amber');
 await click('[data-mode="wrong"]','MISMATCH','#resultTitle');await focus('#compareRows',1.48,'matrix');
 await at(47.1);
 setChapter(9,[['OMISSION',C.amber],['IS',C.cream],['VISIBLE.',C.cream]],'3/4','no-edit matches',['If the target edit is omitted, one row still disagrees.'],'amber');
 await click('[data-mode="omission"]','MISMATCH','#resultTitle');await focus('#compareRows',1.49,'matrix');
 await at(51.4);
 setChapter(10,[['EDIT',C.cream],['TWICE?',C.amber]],'0','old anchors after first edit',['The second attempt finds no exact old phrase.','The model refuses it. The state remains unchanged.'],'amber');
 await click('[data-mode="repeat"]','REFUSED','#resultTitle');await focus('#resultBox',1.27,'matrix');
 await at(56.2);
}
async function part3(){
 await at(56.2);
 setChapter(11,[['PROVE',C.lime],['THE',C.cream],['PROPERTY.',C.cream]],'Lean','actual pinned theorem',['The exact source theorem shows the global-mutant vector is unequal.','Historical CI on the pinned head passed; this browser is not executing Lean.']);
 await click('[data-mode="global"]','MISMATCH','#resultTitle');await click('#seeProof','global_mutant_detected','#proofCode');await focus('.code-wrap',1.52,'proof');
 await at(65.1);
 setChapter(12,[['ONE',C.lime],['ANCHOR.',C.cream],['OR',C.cream],['NONE.',C.cream]],'REFUSE','ambiguous input',['Two exact matches cannot be silently changed.','The token guard refuses, preserving both target and sibling.']);
 await click('[data-proof="anchor"]','repeated_anchor','#proofCode');await selectToken('ambiguous','Refused');await focus('.token-panel',1.21,'proof');
 await at(71.7);
 setChapter(13,[['REPRODUCIBLE',C.lime],['EVIDENCE.',C.cream]],'19,532','bounded synthetic checks',['Fresh Python replay: zero oracle disagreements.','The formal theorems and exact source hashes remain inspectable.']);
 await focus('.check-panel',1.35,'proof');
 await at(77.4);
 setChapter(14,[['PROOF',C.cream],['IS',C.cream],['NOT',C.amber],['PERMISSION.',C.cream]],'HOLD','legal authority unresolved',['Assessment year 2015 and a deemed calendar date use different axes.','No current-law determination or independent legal signoff.'],'amber');
 await click('[data-next="4"]','WITHHELD','.final h2');await focus('.timeline',1.32,'hold');
 await at(83.7);
 setChapter(15,[['TRACEABLE',C.lime],['REASONING.',C.cream]],'WITHHELD','review status',['Source lineage. Finite model. Visible counterexamples.','The moat: we expose what can be proved and what must be reviewed.'],'amber');
 await focus('.final',1.25,'hold');await at(90);
}

function exactFocus(sel,z,kind){const r=rect(sel),b=chooseStage(kind);z=Math.max(.83,Math.min(z,Math.min((b[2]-65)/Math.max(1,r.w),(b[3]-65)/Math.max(1,r.h))));cam={x:r.x+r.w/2,y:r.y+r.h/2,s:z,stage:b};target=r}
async function prepare(part){
 actions=[];frames=0;prev=null;source=null;target=null;
 frame.contentWindow.location.hash='story';
 // Use the app's actual navigation control; no direct source-data mutation.
 $('.brand').click();await wait(450);
 cam={x:720,y:490,s:.89,stage:baseStage.slice()};cursor=[1210,420];pulse=-9999;
 if(part===1){await snapshot();return}
 if(part===2){
   $('[data-next="1"]').click();await wait(450);
   const button=$('[data-doc="3"]'),b=rect('[data-doc="3"]');cursor=[b.x+b.w/2,b.y+b.h/2];button.click();await wait(300);
   if(!$('#sourceDetail h2').textContent.includes('Jan 2026'))throw Error('resume source view failed');
   actions.push({type:'resume_setup',observed:$('#sourceDetail h2').textContent});
   setChapter(5,[['TWO',C.lime],['DATED',C.cream],['OBSERVATIONS.',C.cream]],'2','matching count vectors',['2023 p350 and 2026 pp374–375.','Both record the old phrase retained in (2) and (3).']);
   exactFocus('#sourceDetail',1.2,'source');
 } else {
   $('[data-step="2"]').click();await wait(450);
   const b=rect('[data-mode="repeat"]');cursor=[b.x+b.w/2,b.y+b.h/2];$('[data-mode="repeat"]').click();await wait(300);
   if($('#resultTitle').textContent!=='REFUSED')throw Error('resume refusal view failed');
   actions.push({type:'resume_setup',observed:$('#resultTitle').textContent});
   setChapter(10,[['EDIT',C.cream],['TWICE?',C.amber]],'0','old anchors after first edit',['The second attempt finds no exact old phrase.','The model refuses it. The state remains unchanged.'],'amber');
   exactFocus('#resultBox',1.27,'matrix');
 }
 frame.contentWindow.scrollTo(0,0);await snapshot();prev=null;snapTime=-5000;chapterStart=performance.now()-10000;
 // Remove synthetic setup chapter entries; actual timed story actions start after recorder.
 actions=actions.filter(x=>x.type==='resume_setup');
}
async function recordSegment(part){
 let running=true;const btns=[...document.querySelectorAll('[data-record]')];btns.forEach(b=>b.disabled=true);
 const offsets={1:0,2:27.6,3:56.2},ends={1:27.6,2:56.2,3:90},fns={1:part1,2:part2,3:part3};
 try{
  css=await(await fetch('app/style.css')).text();if(!frame.contentDocument||!$('#heroRows'))throw Error('Local app not loaded');
  status.textContent='Preparing segment '+part;await prepare(part);draw(performance.now());canvas.toDataURL('image/png');
  const stream=canvas.captureStream(30),rec=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp8',videoBitsPerSecond:7_000_000});
  let chunks=[],stopped=new Promise(r=>rec.onstop=r);rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
  function loop(t){if(running){draw(t);requestAnimationFrame(loop)}}
  rec.start(1000);let actualStart=performance.now();startTime=actualStart-offsets[part]*1000;chapterStart=actualStart-9000;
  requestAnimationFrame(loop);await fns[part]();
  let duration=(performance.now()-actualStart)/1000;rec.stop();running=false;await stopped;let blob=new Blob(chunks,{type:'video/webm'});
  status.textContent='Saving segment '+part+' ('+Math.round(blob.size/1024/1024)+' MB)…';
  const out=await fetch('/recording/'+part,{method:'POST',body:blob});if(!out.ok)throw Error('video save failed');const video=await out.json();
  const receipt={title:'Malaysia Law Audit · Scope Lab film segment '+part,part,global_start:offsets[part],global_end:ends[part],duration,actual_frame_draws:frames,video,source_pin:frame.contentWindow.LAW_DEMO.revision,actions,scope:'Actual local UI interactions; rendered DOM snapshots composited in continuous browser camera motion. Historical CI and finite checks, not a fresh Lean run or legal determination.'};
  const r=await fetch('/receipt/'+part,{method:'POST',body:JSON.stringify(receipt,null,2)});if(!r.ok)throw Error('receipt save failed');
  status.textContent='Saved segment '+part+': '+video.bytes+' bytes; '+actions.filter(x=>x.type==='click'||x.type==='select').length+' verified UI interactions.';
 }catch(e){running=false;console.error(e);status.textContent='Recording error: '+e.message}
 finally{btns.forEach(b=>b.disabled=false)}
}
document.querySelectorAll('[data-record]').forEach(b=>b.onclick=()=>recordSegment(Number(b.dataset.record)));

async function saveUiState(name,clickInfo,selectors){
 await snapshot();
 const imageCanvas=document.createElement('canvas');imageCanvas.width=VW;imageCanvas.height=fullH;
 const ic=imageCanvas.getContext('2d');ic.drawImage(source.image,0,0);
 const blob=await new Promise(r=>imageCanvas.toBlob(r,'image/png'));
 if(!blob)throw Error('PNG capture failed');
 const result=await fetch('/state/'+name,{method:'POST',body:blob});if(!result.ok)throw Error('save state '+name);
 const geom={name,width:VW,height:fullH,source_pin:frame.contentWindow.LAW_DEMO.revision,click:clickInfo,rects:Object.fromEntries(selectors.map(s=>[s,rect(s)])),byte_receipt:await result.json()};
 const out=await fetch('/geometry/'+name,{method:'POST',body:JSON.stringify(geom,null,2)});if(!out.ok)throw Error('save geometry '+name);
}
async function act(sel,expected,where){
 const r=rect(sel);$(sel).click();await wait(410);frame.contentWindow.scrollTo(0,0);
 const observed=where?$(where).textContent:frame.contentDocument.querySelector('.screen:not([hidden])').innerText;
 if(!observed.includes(expected))throw Error('expected '+expected+' at '+sel);
 return {selector:sel,point:[r.x+r.w/2,r.y+r.h/2],expected,observed:where?observed.trim():expected};
}
document.querySelector('#collect').onclick=async()=>{
 const btn=document.querySelector('#collect');btn.disabled=true;
 try{
  css=await(await fetch('app/style.css')).text();$('.brand').click();await wait(420);await saveUiState('hero',null,['#heroRows','#heroRows .target','[data-next="1"]']);status.textContent='Captured hero';
  const states=[
   ['insert','[data-next="1"]','Follow the evidence.',null,['#sourceDetail','[data-doc="1"]']],
   ['edit','[data-doc="1"]','Act 785 · s21','#sourceDetail h2',['#sourceDetail','[data-doc="2"]']],
   ['obs2023','[data-doc="2"]','Nov 2023','#sourceDetail h2',['#sourceDetail','[data-doc="3"]']],
   ['obs2026','[data-doc="3"]','Jan 2026','#sourceDetail h2',['#sourceDetail','[data-next="2"]']],
   ['scoped','[data-next="2"]','Change the rule.',null,['.lab-main','#compareRows','#resultBox','[data-mode="global"]']],
   ['global','[data-mode="global"]','MISMATCH','#resultTitle',['#compareRows','#resultBox','[data-mode="wrong"]','#seeProof']],
   ['wrong','[data-mode="wrong"]','MISMATCH','#resultTitle',['#compareRows','#resultBox','[data-mode="omission"]']],
   ['omit','[data-mode="omission"]','MISMATCH','#resultTitle',['#compareRows','#resultBox','[data-mode="repeat"]']],
   ['repeat','[data-mode="repeat"]','REFUSED','#resultTitle',['#compareRows','#resultBox','[data-mode="global"]']]
  ];
  for(let [name,sel,expected,where,selectors] of states){let c=await act(sel,expected,where);await saveUiState(name,c,selectors);status.textContent='Captured '+name}
  let c=await act('[data-mode="global"]','MISMATCH','#resultTitle');const proofClick=await act('#seeProof','global_mutant_detected','#proofCode');
  await saveUiState('proof',Object.assign(proofClick,{preceding:c}),['.code-wrap','.check-panel','[data-proof="anchor"]','#tokenCase']);status.textContent='Captured proof';
  let anchorClick=await act('[data-proof="anchor"]','repeated_anchor','#proofCode');
  let r=rect('#tokenCase'),el=$('#tokenCase');el.value='ambiguous';el.dispatchEvent(new Event('change',{bubbles:true}));await wait(150);
  let value=$('#tokenResult').textContent;if(!value.includes('Refused'))throw Error('expected ambiguous refusal');
  await saveUiState('anchor',{selector:'#tokenCase',point:[r.x+r.w/2,r.y+r.h/2],expected:'Refused',observed:value,preceding:anchorClick},['.token-panel','.check-panel','[data-next="4"]']);status.textContent='Captured anchor';
  c=await act('[data-next="4"]','WITHHELD','.final h2');await saveUiState('hold',c,['.timeline','.final']);status.textContent='Saved 13 verified UI states';
 }catch(e){status.textContent='Capture error: '+e.message;console.error(e)}finally{btn.disabled=false}
};
