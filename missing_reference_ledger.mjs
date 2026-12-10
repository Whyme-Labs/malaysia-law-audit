// Occurrence-level coverage, not a count of legal defects or repaired law.
const check=(b,m)=>{if(!b)throw Error(m)};
const hex=(s,n)=>typeof s==="string"&&new RegExp("^[0-9a-f]{"+n+"}$").test(s);
const key=(s,l,t,h)=>JSON.stringify([s,l,t,h]);
function baselineKey(c){
 check(c.kind==="missing_from_snapshot"&&hex(c.source_sha256,64)&&Number.isInteger(c.line)&&c.line>0&&typeof c.source==="string"&&typeof c.target==="string","Invalid baseline row");
 return key(c.source,c.line,c.target,c.source_sha256);
}
function reviewKey(r){
 check(hex(r.baseline_source_sha256,64)&&Number.isInteger(r.line)&&r.line>0&&typeof r.source==="string"&&typeof r.target==="string","Invalid review row");
 check(r.ir_eligible===false&&r.review_required===true,"Unreviewed promotion");
 return key(r.source,r.line,r.target,r.baseline_source_sha256);
}
function collect(schedule,finance,historical){
 check(schedule.revision===finance.revision&&finance.revision===historical.revision,"Corpus revision mismatch");
 check(finance.baseline_commit===historical.baseline_commit,"Baseline commit mismatch");
 const rows=[];
 for(const r of schedule.results){
  const bucket={title_year_artifact:"extraction_artifact",cross_act_target_file_present:"cross_instrument_file_present",cross_act_instrument_unindexed:"target_coverage_gap",cross_act_target_file_missing:"target_coverage_gap"}[r.status];
  check(bucket,"Unsupported v26 status");rows.push({id:reviewKey(r),version:"v0.26",bucket});
 }
 for(const {anchor:a,result:r} of finance.results){
  check(baselineKey(a)===reviewKey(r),"Finance anchor mismatch");
  let bucket;
  if(r.status==="next_heading_artifact")bucket="extraction_artifact";
  else if(r.status==="cross_instrument_amendment_context"){
   bucket={target_file_present:"cross_instrument_file_present",instrument_not_in_selected_index:"target_coverage_gap"}[r.target_state];
  }
  check(bucket,"Unsupported v27 status");rows.push({id:reviewKey(r),version:"v0.27",bucket});
 }
 for(const c of historical.cases){
  check(c.legal_status==="independent_review_pending"&&c.target_state==="current_version_unverified"&&c.ir_eligible===false,"Unsupported v28 promotion");
  rows.push({id:baselineKey(c),version:"v0.28",bucket:"historical_context_only"});
 }
 check(schedule.results.length===43&&finance.results.length===48&&historical.cases.length===22,"Reviewed cluster count drift");
 return rows;
}
// A line-level key is not necessarily a unique occurrence: the frozen scanner
// does not retain a match offset. Preserve multiplicity and defer collisions.
function baselineMultiplicity(baseline){
 const observed=new Map();
 for(const c of baseline){const k=baselineKey(c);observed.set(k,(observed.get(k)||0)+1);}
 return observed;
}
function baselineDiagnostics(baseline){
 const observed=baselineMultiplicity(baseline),collisions=[];
 for(const [id,count] of observed)if(count>1){
  const [source,line,target,source_sha256]=JSON.parse(id);
  collisions.push({source,line,target,source_sha256,count});
 }
 collisions.sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
 return {occurrences:baseline.length,distinct_line_keys:observed.size,
  ambiguous_key_groups:collisions.length,ambiguous_occurrences:collisions.reduce((n,x)=>n+x.count,0),
  excess_occurrences:baseline.length-observed.size,collisions};
}
function reconcileLedger(reports,baseline,baselineTotal,complete=false){
 check(Number.isInteger(baselineTotal)&&baselineTotal>0,"Invalid baseline total");
 check(complete?baseline.length===baselineTotal:baseline.length<=baselineTotal,"Baseline coverage mismatch");
 const observed=baselineMultiplicity(baseline);
 const reviewed=new Set(),by_version={},by_bucket={};
 for(const r of collect(...reports)){
  check(!reviewed.has(r.id),"Review double count");
  check(observed.has(r.id),"Reviewed occurrence not in baseline");
  check(observed.get(r.id)===1,"Ambiguous reviewed occurrence: "+r.id);
  reviewed.add(r.id);by_version[r.version]=(by_version[r.version]||0)+1;by_bucket[r.bucket]=(by_bucket[r.bucket]||0)+1;
 }
 check(reviewed.size<=baselineTotal,"Reviewed count exceeds baseline");
 return {baseline_missing_occurrences:baselineTotal,classified_for_review:reviewed.size,not_yet_classified:baselineTotal-reviewed.size,by_version,by_bucket,confirmed_current_legal_defects:0};
}
function ledgerSelfTest(reports,baseline,total,complete=false){
 const result=reconcileLedger(reports,baseline,total,complete),negative_controls=[];
 const clone=x=>JSON.parse(JSON.stringify(x));
 function reject(name,fn){
  const r=clone(reports),b=clone(baseline),args={total,complete};fn(r,b,args);
  let failed=false;try{reconcileLedger(r,b,args.total,args.complete)}catch{failed=true}check(failed,"Accepted "+name);negative_controls.push(name);
 }
 const reviewedKey=collect(...reports)[0].id;
 const reviewedIndex=baseline.findIndex(c=>baselineKey(c)===reviewedKey);
 check(reviewedIndex>=0,"Missing reviewed fixture");
 reject("duplicate baseline row",(_,b,a)=>{b.push(clone(b[reviewedIndex]));a.total++;});
 reject("missing reviewed baseline row",(_,b,a)=>{b.splice(reviewedIndex,1);if(a.complete)a.total--;});
 reject("review double count",r=>r[0].results[1]=r[0].results[0]);
 reject("cross-version duplicate",r=>{const s=r[0].results[0],h=r[2].cases[0];h.source=s.source;h.line=s.line;h.target=s.target;h.source_sha256=s.baseline_source_sha256;});
 reject("changed source hash",r=>r[0].results[0].baseline_source_sha256="0".repeat(64));
 reject("unreviewed IR promotion",r=>r[1].results[0].result.ir_eligible=true);
 reject("unverified current-law target promotion",r=>r[2].cases[0].target_state="present");
 reject("different corpus revision",r=>r[2].revision="0".repeat(40));
 reject("bad baseline total",(_,__,a)=>a.total=0);
 // Two unreviewed matches at the same line and target must remain two occurrences.
 const repeated={...clone(baseline[reviewedIndex]),source:"synthetic/unreviewed.md"};
 const extended=[...baseline,repeated,clone(repeated)];
 const extendedResult=reconcileLedger(reports,extended,total+2,complete);
 check(extendedResult.classified_for_review===result.classified_for_review&&extendedResult.not_yet_classified===result.not_yet_classified+2,"Unreviewed duplicate lost or promoted");
 const before=baselineDiagnostics(baseline),after=baselineDiagnostics(extended);
 check(after.occurrences===before.occurrences+2&&after.distinct_line_keys===before.distinct_line_keys+1&&after.ambiguous_key_groups===before.ambiguous_key_groups+1&&after.ambiguous_occurrences===before.ambiguous_occurrences+2,"Multiplicity diagnostics mismatch");
 return {result,negative_controls,positive_controls:["unreviewed repeated line key retained"]};
}
export {baselineKey,baselineDiagnostics,collect,reconcileLedger,ledgerSelfTest};
