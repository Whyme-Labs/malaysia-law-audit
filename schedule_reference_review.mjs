// Independent annotation reconciliation for the Act 860 schedule cluster.
function reconcile(report,evidence){
  const check=(ok,msg)=>{if(!ok)throw Error(msg)};
  const key=(row,act,target)=>JSON.stringify([row,act,target.toUpperCase()]);
  check(report.revision===evidence.revision,"corpus revision mismatch");
  check(evidence.ir_eligible===false&&evidence.legal_status==="independent_review_pending","unsupported legal promotion");
  const expected=new Map();
  for(const row of evidence.official_schedule.rows)for(const target of row.targets){
    const k=key(row.row,row.act,target);
    check(!expected.has(k),"duplicate official annotation");expected.set(k,row.page);
  }
  const seen=new Set(),files=new Map(),gaps=new Map();
  for(const f of evidence.target_states){check(!files.has(f.path),"duplicate target file evidence");files.set(f.path,f);}
  for(const g of evidence.additional_evidence){
    const k=key(g.row,g.act,g.target);check(!gaps.has(k),"duplicate gap evidence");gaps.set(k,g);
  }
  let present=0,coverage=0,artifact=0;
  for(const r of report.results){
    check(r.review_required===true&&r.ir_eligible===false,"unsupported candidate promotion");
    const k=key(r.row,r.act,r.target);check(!seen.has(k),"duplicate occurrence");seen.add(k);
    if(r.status==="title_year_artifact"){
      const a=evidence.official_schedule.title_year_artifact;
      check(k===key(a.row,a.act,a.target)&&!expected.has(k)&&r.target_paths.length===0,"incorrect artifact");
      artifact++;continue;
    }
    check(expected.has(k),"reference not in official annotation");expected.delete(k);
    if(r.status==="cross_act_target_file_present"){
      check(r.target_paths.length===1,"ambiguous present target");
      const t=r.target_paths[0],f=files.get(t.path);
      check(f&&f.blob===t.blob&&f.state==="body_present","target body or blob not verified");
      files.delete(t.path);present++;
    }else if(r.status==="cross_act_target_file_missing"||r.status==="cross_act_instrument_unindexed"){
      check(r.target_paths.length===0,"unexpected target path");
      const g=gaps.get(k);
      check(g&&(r.status==="cross_act_target_file_missing"?g.classification==="stale_consolidation":g.classification==="instrument_coverage_gap"),"gap classification mismatch");
      gaps.delete(k);coverage++;
    }else throw Error("unresolved schedule case");
  }
  check(expected.size===0&&files.size===0&&gaps.size===0,"unmatched evidence");
  check(present===40&&coverage===2&&artifact===1&&report.results.length===43,"cluster conservation");
  return {occurrences:43,cross_act_body_present:present,external_coverage_evidence:coverage,title_year_artifact:artifact,legal_defects_confirmed:0};
}
function selfTestReview(report,evidence){
  const clone=x=>JSON.parse(JSON.stringify(x));
  const result=reconcile(report,evidence),negative_controls=[];
  function reject(name,mutate){const r=clone(report),e=clone(evidence);mutate(r,e);let rejected=false;try{reconcile(r,e)}catch{rejected=true}if(!rejected)throw Error("accepted "+name);negative_controls.push(name)}
  reject("lost occurrence",r=>r.results.pop());
  reject("wrong named Act",r=>r.results[0].act="860");
  reject("duplicate occurrence",r=>r.results[1]=clone(r.results[0]));
  reject("target blob drift",(r,e)=>e.target_states[0].blob="0".repeat(40));
  reject("inactive target presented as recovered",(r,e)=>e.target_states[0].state="inactive_marker");
  reject("changed official annotation",(r,e)=>e.official_schedule.rows[0].targets[0]="8A");
  reject("unexplained coverage gap",(r,e)=>e.additional_evidence.pop());
  reject("incorrect title artifact",r=>{const x=r.results.find(x=>x.status==="title_year_artifact");x.target="2020"});
  reject("unsupported promotion",r=>r.results[0].ir_eligible=true);
  reject("legal conclusion",(r,e)=>e.legal_status="confirmed");
  return {result,negative_controls};
}
export {reconcile,selfTestReview};
