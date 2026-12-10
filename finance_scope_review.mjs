// Reconcile the frozen Finance review without making a legal determination.
function reconcileFinance(report,observed){
 const check=(b,m)=>{if(!b)throw Error(m)};
 const key=c=>JSON.stringify([c.source,c.line,c.target,c.source_sha256,c.kind,c.scope,c.target_paths]);
 const counts={reviewed:0,headings:0,cross_instrument:0,target_occurrences_present:0,target_files_present:0,unindexed_occurrences:0,unclassified:0};
 check(report.legal_status==="independent_review_pending"&&report.ir_eligible===false,"premature legal promotion");
 const rows=new Set(observed.map(key));check(rows.size===observed.length,"duplicate baseline occurrence");
 const heads=new Map(report.next_headings.map(h=>[h.path,h]));check(heads.size===report.next_headings.length,"duplicate heading evidence");
 const targets=new Map(report.target_states.map(t=>[t.path,t]));check(targets.size===report.target_states.length,"duplicate target evidence");
 const used=new Set(),scopeCounts={};
 for(const {anchor,result:r} of report.results){
  check(rows.delete(key(anchor)),"duplicate or unmatched baseline occurrence");
  check(r.ir_eligible===false&&r.review_required===true,"premature IR eligibility");
  check(r.source===anchor.source&&r.line===anchor.line&&r.target===anchor.target&&r.source_blob===anchor.source_blob&&r.baseline_source_sha256===anchor.source_sha256,"occurrence identity drift");
  counts.reviewed++;
  if(r.status==="next_heading_artifact"){
    counts.headings++;
    const path=anchor.source.slice(0,anchor.source.lastIndexOf("/")+1)+r.next.file;
    const h=heads.get(path);
    check(h&&h.heading==="# Section "+r.next.n+". "+r.next.heading&&/^[0-9a-f]{40}$/.test(h.blob),"unverified following heading");
    heads.delete(path);
  }else if(r.status==="cross_instrument_amendment_context"){
    counts.cross_instrument++;
    check(r.principal&&r.principal.title&&r.principal.declaration?.blob,"missing chapter provenance");
    const title=r.principal.title;scopeCounts[title]=(scopeCounts[title]||0)+1;
    if(r.target_state==="target_file_present"){
      check(r.target_paths.length===1,"ambiguous target");
      const t=r.target_paths[0],e=targets.get(t.path);check(e&&e.blob===t.blob&&e.state==="body_present","target evidence mismatch");
      used.add(t.path);counts.target_occurrences_present++;
    }else if(r.target_state==="instrument_not_in_selected_index"){
      check(r.target_paths.length===0,"unindexed target path");
      counts.unindexed_occurrences++;
    }else throw Error("Unreconciled target state");
  }else counts.unclassified++;
 }
 counts.target_files_present=used.size;
 check(!rows.size&&!heads.size&&used.size===targets.size,"unmatched evidence");
 for(const [k,v] of Object.entries(counts))check(report.totals[k]===v,"count drift "+k);
 check(JSON.stringify(Object.entries(scopeCounts).sort())===JSON.stringify(Object.entries(report.scopedByAct).sort()),"scope count drift");
 return counts;
}
function selfTestReview(report,observed){
 const result=reconcileFinance(report,observed),checks=[];
 const clone=x=>JSON.parse(JSON.stringify(x));
 function reject(name,fn){const r=clone(report),o=clone(observed);fn(r,o);let caught=false;try{reconcileFinance(r,o)}catch{caught=true}if(!caught)throw Error("accepted "+name);checks.push(name)}
 reject("missing occurrence",r=>r.results.pop());
 reject("duplicate occurrence",r=>r.results[1]=clone(r.results[0]));
 reject("identity drift",r=>r.results[0].result.target="123");
 reject("wrong following heading",r=>r.next_headings[0].heading="# Section 99. Other");
 reject("target tombstone",r=>r.target_states[0].state="inactive_marker");
 reject("target blob drift",r=>r.target_states[0].blob="0".repeat(40));
 reject("unsupported promotion",r=>r.results[0].result.ir_eligible=true);
 reject("count drift",r=>r.totals.headings++);
 reject("scope count drift",r=>r.scopedByAct["Customs Act 1967"]++);
 reject("unverified legal confirmation",r=>r.legal_status="confirmed");
 return {result,negative_controls:checks};
}
export {reconcileFinance,selfTestReview};
