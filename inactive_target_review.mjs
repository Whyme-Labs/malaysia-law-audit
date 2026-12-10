// Metadata conservation and review guards. Does not infer legal validity.
function reconcile(register,observed){
  const check=(ok,msg)=>{if(!ok)throw Error(msg)};
  const hex=(x,n)=>typeof x==="string"&&new RegExp("^[0-9a-f]{"+n+"}$").test(x);
  const key=c=>JSON.stringify([c.instrument,c.source,c.line,c.target,c.kind,c.scope,c.source_sha256,c.target_paths]);
  check(register.version==="v0.25"&&hex(register.corpus_revision,40)&&hex(register.baseline_commit,40),"bad provenance");
  check(observed.counts.missing_from_snapshot===register.totals.missing_target_occurrences,"missing count mismatch");
  check(observed.counts.inactive_or_empty_target===register.totals.inactive_target_occurrences,"inactive count mismatch");
  check(observed.inactive.length===register.cases.length&&register.cases.length===register.totals.inactive_target_occurrences,"case count mismatch");
  const files=new Map(observed.inventory.map(x=>[x.path,x]));
  check(files.size===observed.inventory.length,"duplicate observed reports");
  check(register.report_inventory.length===register.totals.reports_retrieved,"report inventory count");
  const selected=new Set();
  for(const x of register.report_inventory){
    const y=files.get(x.path);
    check(!selected.has(x.path),"duplicate registered report");selected.add(x.path);
    check(y&&y.sha===x.sha&&y.count===x.count,"report pin or count mismatch: "+x.path);
  }
  const rows=new Map(observed.inactive.map(c=>[key(c),c]));
  check(rows.size===observed.inactive.length,"duplicate occurrence in baseline");
  const bucketCounts={context_exclusion:0,context_review:0,residual_reference:0};
  const ids=new Set();
  for(const c of register.cases){
    check(rows.delete(key(c)),"unmatched or duplicate case: "+c.review_id);
    check(!ids.has(c.review_id)&&typeof c.review_id==="string"&&c.review_id.length>0,"duplicate review id");ids.add(c.review_id);
    check(hex(c.source_blob,40)&&hex(c.target_blob,40)&&hex(c.source_sha256,64),"invalid source pin");
    check(c.target_paths.length===1,"unexpected target multiplicity");
    check(Object.hasOwn(bucketCounts,c.bucket),"unknown bucket");
    check(typeof c.note==="string"&&c.note.length>0&&typeof c.reason_code==="string"&&c.reason_code.length>0,"missing annotation");
    check(c.legal_status==="independent_review_pending"&&c.ir_eligible===false,"unreviewed legal promotion");
    for(const pin of c.additional_pins)check(hex(pin.blob,40)&&typeof pin.path==="string"&&typeof pin.role==="string","bad additional pin");
    bucketCounts[c.bucket]++;
  }
  check(rows.size===0,"unreviewed baseline occurrence");
  for(const k of Object.keys(bucketCounts))check(bucketCounts[k]===register.totals.buckets[k],"bucket conservation: "+k);
  check(register.totals.current_legal_defects_confirmed===0,"illegal promotion of research review");
  return {reports_pinned:selected.size,missing_occurrences:observed.counts.missing_from_snapshot,inactive_occurrences:observed.inactive.length,buckets:bucketCounts,legal_defects_confirmed:0};
}
function selfTest(register,observed){
 const clone=x=>JSON.parse(JSON.stringify(x));const result=reconcile(register,observed);
 const checks=[];
 function rejects(name,fn){
   let rejected=false;try{fn()}catch{rejected=true}
   if(!rejected)throw Error("negative control accepted: "+name);checks.push(name);
 }
 let r=clone(register),o=clone(observed);
 o.counts.missing_from_snapshot--;rejects("missing count drift",()=>reconcile(register,o));
 o=clone(observed);o.counts.inactive_or_empty_target--;rejects("inactive count drift",()=>reconcile(register,o));
 o=clone(observed);o.inactive[0].line++;rejects("wrong occurrence identity",()=>reconcile(register,o));
 o=clone(observed);o.inventory[0].sha="0".repeat(40);rejects("changed baseline report",()=>reconcile(register,o));
 r=clone(register);r.cases[1]=clone(r.cases[0]);rejects("duplicate review occurrence",()=>reconcile(r,observed));
 r=clone(register);r.cases[0].ir_eligible=true;rejects("premature IR eligibility",()=>reconcile(r,observed));
 r=clone(register);r.cases[0].legal_status="confirmed";rejects("premature legal confirmation",()=>reconcile(r,observed));
 r=clone(register);r.cases[0].bucket="unknown";rejects("unrecognised bucket",()=>reconcile(r,observed));
 r=clone(register);r.totals.buckets.residual_reference++;rejects("bucket count drift",()=>reconcile(r,observed));
 r=clone(register);r.cases[0].source_blob="bad";rejects("invalid source pin",()=>reconcile(r,observed));
 r=clone(register);r.report_inventory[1]=clone(r.report_inventory[0]);rejects("duplicate registered report",()=>reconcile(r,observed));
 r=clone(register);r.totals.current_legal_defects_confirmed=1;rejects("unsupported conclusion",()=>reconcile(r,observed));
 return {result,negative_controls:checks};
}
export {reconcile,selfTest};
