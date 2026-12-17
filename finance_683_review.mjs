// Historical reference review only. Never resolves current legal effect.
const ensure=(ok,msg)=>{if(!ok)throw Error(msg)};
const norm=s=>s.trim().replace(/\s+/g," ").toLowerCase();
const hex=(s,n)=>typeof s==="string"&&new RegExp("^[0-9a-f]{"+n+"}$").test(s);
const filename=n=>"s-"+String(n).padStart(3,"0")+".md";
const occurrence=c=>JSON.stringify([c.source,c.line,c.target,c.source_sha256,c.kind,c.scope,c.target_paths]);
function buildScope(manifest,readme,source,buildFinanceIndex){
  const decls=manifest.declarations.map(d=>({...d,text:source(d.file)}));
  const index=buildFinanceIndex(readme,decls);
  const mapping=source(filename(2)).split(/\r?\n/)[2]??"";
  const entries=[...mapping.matchAll(/([^,]+?)\s+\[Act\s+(\d+)\]/gi)].map(m=>({title:norm(m[1].replace(/^\s*(?:2\.\s+The|the|and the)\s+/i,"")),act:m[2]}));
  ensure(/\bChapters II, III, IV and V respectively\./.test(mapping),"Explicit chapter mapping absent");
  ensure(entries.length===4&&index.chapters.length===4,"Chapter mapping cardinality");
  for(let i=0;i<entries.length;i++){
    ensure(entries[i].act===index.chapters[i].act&&entries[i].title===norm(index.chapters[i].title),"Chapter mapping drift");
  }
  return index;
}
function referenceSpan(line,target){
  const spans=[];
  for(const m of line.matchAll(/\bsections?\s+(\d+[a-z]*(?:\s*(?:,\s*|,?\s+(?:and|or)\s+)\d+[a-z]*)*)\b/gdi)){
    const [a,b]=m.indices[1];
    for(const t of line.slice(a,b).matchAll(/\d+[a-z]*/gi)){
      if(t[0].toUpperCase()===target)spans.push({start:a+t.index,end:a+t.index+t[0].length,reference_start:m.index,reference_end:m.index+m[0].length});
    }
  }
  ensure(spans.length===1,"Missing or nonunique reference token");
  return spans[0];
}
function verifyOperations(manifest,source,index){
  const found=new Set();
  for(const o of manifest.operations){
    const file=filename(o.section),ls=source(file).split(/\r?\n/),line=ls.slice(1).find(l=>l.trim())??"",e=index.entries.find(x=>x.file===file);
    ensure(e&&norm(ls[0])===norm("# Section "+e.n+". "+e.heading),"Operation heading drift");
    ensure(index.chapters.some(c=>c.act==="53"&&c.start<o.section&&o.section<=c.end),"Operation chapter drift");
    ensure(/principal Act is amended/i.test(line),"Operation instruction missing");
    const target=o.target.toLowerCase(),id=new RegExp("^"+target+"\\.\\s","im");
    if(o.operation==="replace")ensure(new RegExp("\\bsubstituting for section "+target+"\\b","i").test(line)&&id.test(ls.join("\n")),"Replacement evidence missing");
    else if(o.operation==="delete")ensure(new RegExp("\\bdeleting section "+target+"\\b","i").test(line),"Deletion evidence missing");
    else if(o.operation==="insert")ensure(new RegExp("\\binserting after section "+o.after.toLowerCase()+"\\b","i").test(line)&&id.test(ls.join("\n")),"Insertion evidence missing");
    else throw Error("Unsupported operation");
    ensure(!found.has(o.section),"Duplicate operation evidence");found.add(o.section);
  }
  const z=manifest.operation_interaction,d=manifest.operations.find(o=>o.section===z.deletion_section),i=manifest.operations.find(o=>o.section===z.insertion_section);
  ensure(d?.operation==="delete"&&i?.operation==="insert"&&d.target===z.anchor&&i.after===z.anchor&&i.target===z.inserted&&d.section<i.section&&z.status==="literal_order_dependency_review_only","Unsupported operation interaction");
  return manifest.operations;
}
function classifyAnchor(anchor,text,index,operations,transitionalText){
  const ls=text.split(/\r?\n/),file=anchor.source.split("/").at(-1),e=index.entries.find(x=>x.file===file);
  ensure(e&&norm(ls[0])===norm("# Section "+e.n+". "+e.heading),"Source heading drift");
  ensure(anchor.kind==="missing_from_snapshot"&&anchor.scope==="unqualified"&&anchor.target_paths.length===0&&hex(anchor.source_sha256,64),"Unexpected baseline candidate");
  const chapter=index.chapters.find(c=>c.start<e.n&&e.n<=c.end);
  ensure(chapter,"No chapter scope");
  const line=ls[anchor.line-1]??"",span=referenceSpan(line,anchor.target);
  const first=ls.slice(1).find(l=>l.trim())??"";
  const title=norm(chapter.title);
  let role;
  if(e.n===51){
    ensure(chapter.act==="53"&&/principal Act shall apply for the purposes of this Part unless otherwise provided/i.test(transitionalText),"Transitional context not verified");
    ensure(/prior to the amendment of that section under this Act/i.test(first)&&/principal Act prior to the amendment of that section under this Act/i.test(line),"Prior-version wording absent");
    role="prior_version_reference";
  }else{
    ensure(/\bprincipal Act\b/i.test(first)&&/\bis amended\b/i.test(first),"No explicit principal amendment instruction");
    // A competing named instrument is allowed only after a direct, verified target in the declaration.
    const names=[...line.matchAll(/\b(?:Act|Ordinance)\s+\d{4}\b/gi)];
    if(names.length){
      ensure(anchor.line===3&&e.file===chapter.declaration.file&&norm(line.slice(0,span.reference_start)).includes(title)&&!names.some(m=>m.index>line.toLowerCase().indexOf(title)+title.length&&m.index<span.reference_start),"Competing named instrument");
    }
    if(anchor.line===3){
      const prefix=line.slice(0,span.reference_start);
      if(/\binserting after\s*$/i.test(prefix))role="insertion_anchor";
      else if(/\bdeleting\s*$/i.test(prefix))role="deletion_target";
      else if(/\bsubstituting for\s*$/i.test(prefix))role="replacement_target";
      else if(/\bis amended in\s*$/i.test(prefix))role="amendment_target";
      else throw Error("Unsupported direct amendment anchor");
    }else{
      ensure(anchor.line>3,"Unrecognised embedded reference");
      role="embedded_reference";
    }
  }
  const same_act_operation_sections=chapter.act==="53"?operations.filter(o=>o.target===anchor.target).map(o=>o.section):[];
  return {principal_act:chapter.act,role,same_act_operation_sections,target_state:"current_version_unverified",legal_status:"independent_review_pending",ir_eligible:false};
}
function reconcile(manifest,observed){
  ensure(manifest.version==="v0.28"&&hex(manifest.revision,40)&&hex(manifest.baseline_commit,40)&&hex(manifest.baseline_blob,40),"Provenance absent");
  ensure(manifest.cases.length===22&&observed.length===22,"Act 683 count mismatch");
  const rows=new Set(observed.map(occurrence));ensure(rows.size===observed.length,"Duplicate baseline row");
  const totals={reviewed:0,roles:{},principal_acts:{},same_act_operation_evidence:0,current_targets_verified:0};
  const roles=new Set(["amendment_target","insertion_anchor","deletion_target","replacement_target","embedded_reference","prior_version_reference"]);
  for(const c of manifest.cases){
    ensure(rows.delete(occurrence(c)),"Unmatched or duplicate review row");
    ensure(c.source.startsWith(manifest.folder+"/"),"Source instrument drift");
    ensure(c.source_blob===manifest.source_pins[c.source.split("/").at(-1)]&&hex(c.source_blob,40),"Source pin absent");
    ensure(roles.has(c.role)&&manifest.declarations.some(d=>d.act===c.principal_act),"Invalid role or Act");
    ensure(c.target_state==="current_version_unverified"&&c.legal_status==="independent_review_pending"&&c.ir_eligible===false,"Unverified promotion");
    const sections=c.principal_act==="53"?manifest.operations.filter(o=>o.target===c.target).map(o=>o.section):[];
    ensure(JSON.stringify(c.same_act_operation_sections)===JSON.stringify(sections),"Operation evidence mismatch");
    totals.reviewed++;totals.roles[c.role]=(totals.roles[c.role]||0)+1;totals.principal_acts[c.principal_act]=(totals.principal_acts[c.principal_act]||0)+1;
    if(sections.length)totals.same_act_operation_evidence++;
  }
  ensure(!rows.size,"Unreviewed baseline row");
  ensure(JSON.stringify(totals)===JSON.stringify(manifest.totals),"Total drift");
  return totals;
}
function selfTest(manifest,observed){
  const result=reconcile(manifest,observed),negative_controls=[];
  function reject(name,fn){const m=JSON.parse(JSON.stringify(manifest)),o=JSON.parse(JSON.stringify(observed));fn(m,o);let failed=false;try{reconcile(m,o)}catch{failed=true}ensure(failed,"Negative control accepted: "+name);negative_controls.push(name);}
  reject("missing row",m=>m.cases.pop());
  reject("duplicate row",m=>m.cases[1]=m.cases[0]);
  reject("source line drift",m=>m.cases[0].line++);
  reject("source pin drift",m=>m.cases[0].source_blob="0".repeat(40));
  reject("wrong scope",m=>m.cases[0].principal_act="999");
  reject("unknown role",m=>m.cases[0].role="unknown");
  reject("target promotion",m=>m.cases[0].target_state="present");
  reject("legal promotion",m=>m.cases[0].legal_status="confirmed");
  reject("IR promotion",m=>m.cases[0].ir_eligible=true);
  reject("operation evidence mismatch",m=>m.cases[0].same_act_operation_sections=[25]);
  reject("total drift",m=>m.totals.reviewed++);
  reject("duplicate baseline row",(_,o)=>o[1]=o[0]);
  return {result,negative_controls};
}
export {buildScope,referenceSpan,verifyOperations,classifyAnchor,reconcile,selfTest,occurrence};
