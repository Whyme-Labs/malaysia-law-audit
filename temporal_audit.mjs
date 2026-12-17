// Scoped, source-bound numeric audit; no automatic legal determination.
import {extractQuantities,verifySpans} from './quantitative_cues.mjs';
import {assessPartial} from './partial_precedence.mjs';
import {completeFacts} from './relational_ir.mjs';
const check=(b,m)=>{if(!b)throw Error(m);};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const emptyPolicy={version:1,status:"hypothesis_only",edges:[]};
const assumed="assumed_selected_provisions";
const i=x=>Number.isSafeInteger(x)&&Math.abs(x)<=10000;
const deferred=reason=>({status:"deferred",reason});
function verifyPlan(plan,files){
  check(plan.version===1&&plan.status==="developer_authored_review_only"&&/^[0-9a-f]{40}$/.test(plan.revision)&&plan.simulation_date==="2026-12-09"&&plan.day_policy==="integer_elapsed_days_inclusive_upper_bound_not_legal_calendar","Invalid plan");
  const ids=new Map(),lines=new Map(),quantities=new Map();
  for(const s of plan.sources){
    check(!ids.has(s.id)&&/^[a-z][a-z0-9_]*$/.test(s.id),"Invalid source id");
    const f=files[s.path];check(f&&f.sha===s.blob,"Source pin mismatch "+s.id);
    const line=f.lines[s.line-1];check(typeof line==="string"&&line.trim(),"Missing source line");
    ids.set(s.id,s);lines.set(s.id,line);
  }
  for(const q of plan.quantities){
    check(ids.has(q.id)&&!quantities.has(q.id),"Invalid quantity source");
    const line=lines.get(q.id),out=extractQuantities(line,ids.get(q.id));verifySpans(out,line);
    const hits=(out.candidates||[]).filter(x=>["amount","unit","anchor_cue","operator"].every(k=>q[k]===x[k])&&same(q.span,x.span)&&same(q.spans,x.spans));
    check(hits.length===1,"Quantity mismatch "+q.id);quantities.set(q.id,q);
  }
  const expectedLinks={special_override:["mra_special","ira_limit"],pending_restriction:["mra_pending","ira_right"],access_extension:["pdpa_extend","pdpa_base"],deemed_compliance:["osha_deeming","osha_count"]};
  const seen=new Set();
  for(const l of plan.links){
    check(Object.hasOwn(expectedLinks,l.id)&&!seen.has(l.id)&&same([l.source,l.target],expectedLinks[l.id])&&ids.has(l.source)&&ids.has(l.target)&&l.rationale?.trim(),"Reference identity mismatch");
    const line=lines.get(l.source);
    check(Number.isInteger(l.span.start)&&Number.isInteger(l.span.end)&&l.span.start>=0&&l.span.end>l.span.start&&line.slice(l.span.start,l.span.end)===l.reference,"Reference span mismatch");
    seen.add(l.id);
  }
  check(seen.size===Object.keys(expectedLinks).length,"Missing reference links");
  for(const [id,marker] of [["mra_special","Notwithstanding"],["mra_pending","shall not make a representation"],["ira_notice","Provided that"],["pdpa_extend","Notwithstanding"],["osha_deeming","deemed to have complied"]])check(lines.get(id)?.includes(marker),"Missing interpretation cue "+id);
  function amount(id,unit,operator="upper_bound_surface"){
    const q=quantities.get(id);check(q&&q.unit===unit&&q.operator===operator&&i(q.amount)&&q.amount>=0,"Quantity unit/operator mismatch "+id);return q.amount;
  }
  return {amount,verification:{sources:ids.size,quantities:quantities.size,links:seen.size}};
}
const atom=pred=>({op:"atom",pred,args:["x"]}),lit=value=>({op:"literal",value});
function makeEngine(plan,defs){
  const sources=[...new Set(defs.flatMap(d=>d.sources))];
  const sig=id=>({id,sorts:["case"],sources,assumption:"Developer-authored finite interpretation fixture"});
  const predicates=[...new Set(defs.flatMap(d=>[d.guard,...(d.except?[d.except]:[])]))].map(sig);
  const model={version:1,corpus_revision:plan.revision,reviewed_through:plan.simulation_date,sorts:["case"],regions:["MY"],
    sources:plan.sources.map(s=>({id:s.id,path:s.path,blob:s.blob,lines:[s.line,s.line],citation:s.citation})),predicates,events:[...new Set(defs.map(d=>d.event))].map(sig),
    rules:defs.map(d=>({id:d.id,mode:d.mode,synthetic:true,sources:d.sources,assumption:"Review-only selected-source simulation",binding:"manual_review_only",vars:[{id:"x",sort:"case"}],event:{id:d.event,args:["x"]},scope:{from:plan.simulation_date,until:null,regions:["MY"]},when:atom(d.guard),unless:d.except?atom(d.except):lit(false)}))};
  return facts=>{
    check(Object.keys(facts).length===predicates.length&&predicates.every(p=>typeof facts[p.id]==="boolean"),"Complete typed facts required");
    const domains={case:["fixture"]},w={date:plan.simulation_date,region:"MY",domains,finite_domain_assumption:"explicit_closed_simulation",facts:completeFacts(model,domains,Object.keys(facts).filter(k=>facts[k]).map(k=>[k,["fixture"]]))};
    const r=assessPartial(model,w,emptyPolicy,{includeSynthetic:true}),out={};
    for(const g of r.groups)for(const row of g.rules){
      const d=defs.find(x=>x.id===row.rule);
      check(["certain","none"].includes(row.raw.status)&&["certain","none"].includes(row.effective.status),"Non-total fixture");
      // IMPORTANT: v0.19 raw already includes statutory exceptions. Preserve
      // the separately supplied unqualified trigger, not a mislabeled raw.
      out[row.rule]={trigger:facts[d.guard],active:row.effective.status==="certain",event:g.event.id,mode:row.mode};
    }
    check(Object.keys(out).length===defs.length,"Missing rule");
    return {rules:out,conflicts:r.groups.flatMap(g=>g.conflicts.filter(c=>c.effective.status==="certain").map(c=>({kind:c.kind,rules:c.rules,event:g.event.id})))};
  };
}
function createAudit(plan,files){
  const {amount:n,verification}=verifyPlan(plan,files),ordinary=n("ira_limit","day"),noticeDays=n("ira_notice","day"),special=n("mra_special","day"),access=n("pdpa_base","day"),extension=n("pdpa_extend","day"),threshold=n("osha_count","employee","gte"),company=n("company_return","day"),llp=n("llp_annual","day"),firstMonths=n("llp_first","month");
  const r=makeEngine(plan,[
    {id:"ira_limit",event:"entertain_representation",mode:"must_not",guard:"late",except:"special_grant",sources:["ira_limit","ira_notice","mra_special"]},
    {id:"mra_grant",event:"file_representation",mode:"may",guard:"special_grant",sources:["mra_special"]},
    {id:"mra_pending",event:"file_representation",mode:"must_not",guard:"pending",sources:["mra_pending"]}
  ]);
  const pd=makeEngine(plan,[
    {id:"ordinary_due",event:"complete_access",mode:"must",guard:"ordinary_reached",except:"extension_route",sources:["pdpa_base","pdpa_trigger","pdpa_extend"]},
    {id:"extension_due",event:"complete_access",mode:"must",guard:"extended_reached",sources:["pdpa_trigger","pdpa_notice","pdpa_partial","pdpa_extend"]}
  ]);
  const os=makeEngine(plan,[{id:"appointment",event:"appoint_coordinator",mode:"must",guard:"threshold_applies",except:"officer",sources:["osha_count","osha_deeming"]}]);
  const co=makeEngine(plan,[
    {id:"return",event:"company_annual_return",mode:"must",guard:"company_due",sources:["company_return","company_exception"]},
    {id:"declaration",event:"llp_annual_declaration",mode:"must",guard:"llp_due",sources:["llp_annual","llp_first","llp_extension"]}
  ]);
  function retirement(x){
    if(!x||x.applicability!==assumed||!i(x.filing)||typeof x.notice!=="boolean"||!["none","pending","dismissed"].includes(x.route)||x.route==="dismissed"&&(!i(x.communication)||x.communication<0)||x.route!=="dismissed"&&x.communication!==null)return deferred("unknown_or_invalid_fixture");
    if(x.filing<0)return deferred("pre_dismissal_outside_fixture");
    const limit=x.notice?noticeDays:ordinary,communicated=x.route==="dismissed"&&x.filing>=x.communication,end=x.route==="dismissed"?x.communication+special:null;
    const grant=communicated&&x.filing<=end,pending=x.route==="pending"||x.route==="dismissed"&&!communicated;
    const z=r({late:x.filing>limit,special_grant:grant,pending}),a=z.rules;
    return {status:"evaluated",ordinary_limit:limit,special_limit:end,ordinary_trigger:a.ira_limit.trigger,ordinary_bar:a.ira_limit.active,special_permission:a.mra_grant.active,pending_bar:a.mra_pending.active,
      apparent_window_tension:a.ira_limit.trigger&&a.mra_grant.active,residual_window_tension:a.ira_limit.active&&a.mra_grant.active,
      other_admissibility_unresolved:true,outside_special_window_unresolved:communicated&&!grant,distinct_events:a.ira_limit.event!==a.mra_grant.event,conflicts:z.conflicts};
  }
  function pdpa(x){
    if(!x||x.applicability!==assumed||!i(x.day)||x.day<0||!["ordinary","extension"].includes(x.route))return deferred("access_or_refusal_route_requires_review");
    if(x.route==="extension"&&x.extension_conditions!=="assumed_satisfied")return deferred("extension_conditions_unresolved");
    const ex=x.route==="extension",deadline=access+(ex?extension:0),z=pd({ordinary_reached:x.day>=access,extension_route:ex,extended_reached:ex&&x.day>=deadline}).rules;
    return {status:"evaluated",deadline,ordinary_reached:z.ordinary_due.active,extended_reached:z.extension_due.active};
  }
  function osha(x){
    if(!x||x.applicability!==assumed||!i(x.employees)||x.employees<0||typeof x.gazetted!=="boolean"||typeof x.officer!=="boolean")return deferred("unknown_or_invalid_fixture");
    const z=os({threshold_applies:!x.gazetted&&x.employees>=threshold,officer:x.officer}).rules.appointment;
    return {status:"evaluated",threshold,underlying_duty:z.trigger,deemed_satisfied:z.trigger&&x.officer,outstanding_appointment:z.active};
  }
  function entities(x){
    if(!x||x.applicability!==assumed||!i(x.company_day)||!i(x.llp_day)||x.company_day<0||x.llp_day<0||typeof x.incorporation_year!=="boolean"||typeof x.first_llp!=="boolean"||typeof x.extension!=="boolean")return deferred("unknown_or_invalid_fixture");
    if(x.first_llp||x.extension)return {...deferred(x.first_llp?"calendar_months_not_converted":"registrar_extension_unbound"),first_llp_months:firstMonths};
    const z=co({company_due:!x.incorporation_year&&x.company_day>=company,llp_due:x.llp_day>=llp});
    return {status:"evaluated",company_limit:company,llp_limit:llp,company_reached:z.rules.return.active,llp_reached:z.rules.declaration.active,distinct_events:z.rules.return.event!==z.rules.declaration.event,conflicts:z.conflicts};
  }
  return {verification,retirement,pdpa,osha,entities};
}
function benchmark(plan,files){
  const a=createAudit(plan,files),base={applicability:assumed},tests=[],t=(b,n)=>{check(b,n);tests.push(n);};
  const totals={retirement_worlds:0,raw_window_tensions:0,residual_window_tensions:0,hard_conflicts:0,pdpa_worlds:0,osha_worlds:0,entity_worlds:0,deferred_controls:0,mutation_disagreements:{ignore_override:0,wrong_special_anchor:0,ignore_pending:0,extension_anchor:0,exclusive_threshold:0,ignore_deeming:0,conflate_entity_deadlines:0}};
  let witness=null;
  for(const notice of [false,true])for(const [route,communication] of [["none",null],["pending",null],...[0,30,60,75,100,120].map(x=>["dismissed",x])])for(let filing=0;filing<=151;filing++){
    const input={...base,notice,route,communication,filing},z=a.retirement(input),late=filing>60,grant=route==="dismissed"&&filing>=communication&&filing<=communication+30,pending=route==="pending"||route==="dismissed"&&filing<communication;
    check(z.status==="evaluated"&&z.ordinary_trigger===late&&z.ordinary_bar===(late&&!grant)&&z.special_permission===grant&&z.pending_bar===pending&&z.apparent_window_tension===(late&&grant)&&!z.residual_window_tension&&z.distinct_events,"Retirement oracle disagreement: "+JSON.stringify({input,z}));
    totals.retirement_worlds++;totals.raw_window_tensions+=+z.apparent_window_tension;totals.residual_window_tensions+=+z.residual_window_tension;totals.hard_conflicts+=z.conflicts.filter(c=>c.kind==="hard_conflict").length;
    if(late!==z.ordinary_bar)totals.mutation_disagreements.ignore_override++;
    if((route==="dismissed"&&filing>=communication&&filing<=30)!==grant)totals.mutation_disagreements.wrong_special_anchor++;
    if(pending)totals.mutation_disagreements.ignore_pending++;
    if(!notice&&communication===75&&filing===76)witness={input,result:z};
  }
  t(totals.retirement_worlds===2432&&totals.raw_window_tensions>0&&totals.residual_window_tensions===0,"cross-Act sweep");
  t(witness.result.apparent_window_tension&&!witness.result.ordinary_bar&&witness.result.special_permission&&witness.result.other_admissibility_unresolved,"timely special route witness");
  t(!a.retirement({...base,notice:true,route:"none",communication:null,filing:60}).ordinary_trigger,"inclusive upper bound");
  t(a.retirement({...base,notice:false,route:"dismissed",communication:75,filing:106}).outside_special_window_unresolved,"late special route remains unresolved");
  for(const route of ["ordinary","extension"])for(let day=0;day<=45;day++){
    const z=a.pdpa({...base,day,route,extension_conditions:"assumed_satisfied"}),ex=route==="extension";
    check(z.deadline===(ex?35:21)&&z.ordinary_reached===(!ex&&day>=21)&&z.extended_reached===(ex&&day>=35),"PDPA oracle disagreement");
    totals.pdpa_worlds++;if(ex&&(day>=14)!==z.extended_reached)totals.mutation_disagreements.extension_anchor++;
  }
  t(totals.pdpa_worlds===92,"PDPA conditional extension");
  for(let employees=0;employees<=10;employees++)for(const gazetted of [false,true])for(const officer of [false,true]){
    const z=a.osha({...base,employees,gazetted,officer}),d=!gazetted&&employees>=5;
    check(z.underlying_duty===d&&z.deemed_satisfied===(d&&officer)&&z.outstanding_appointment===(d&&!officer),"OSHA oracle disagreement");
    totals.osha_worlds++;if((!gazetted&&employees>5&&!officer)!==z.outstanding_appointment)totals.mutation_disagreements.exclusive_threshold++;
    if(d!==z.outstanding_appointment)totals.mutation_disagreements.ignore_deeming++;
  }
  t(totals.osha_worlds===44,"threshold and deemed satisfaction");
  for(const company_day of [0,29,30,31,89,90,91])for(const llp_day of [0,29,30,31,89,90,91])for(const incorporation_year of [false,true]){
    const z=a.entities({...base,company_day,llp_day,incorporation_year,first_llp:false,extension:false});
    check(z.distinct_events&&z.company_reached===(!incorporation_year&&company_day>=30)&&z.llp_reached===(llp_day>=90)&&z.conflicts.length===0,"entity oracle disagreement");
    totals.entity_worlds++;if((llp_day>=30)!==z.llp_reached)totals.mutation_disagreements.conflate_entity_deadlines++;
  }
  t(totals.entity_worlds===98,"distinct entity/action identities");
  for(const z of [
    a.retirement({...base,notice:false,route:"dismissed",communication:null,filing:70}),
    a.retirement({...base,notice:null,route:"none",communication:null,filing:70}),
    a.retirement({...base,notice:true,route:"none",communication:null,filing:-1}),
    a.retirement({notice:false,route:"none",communication:null,filing:70}),
    a.pdpa({...base,day:22,route:"extension",extension_conditions:"unknown"}),
    a.pdpa({...base,day:22,route:"refused"}),
    a.osha({...base,employees:5,gazetted:false,officer:null}),
    a.entities({...base,company_day:30,llp_day:90,incorporation_year:false,first_llp:true,extension:false}),
    a.entities({...base,company_day:30,llp_day:90,incorporation_year:false,first_llp:false,extension:true})
  ]){check(z.status==="deferred","Deferral control failure");totals.deferred_controls++;}
  t(totals.deferred_controls===9,"incomplete facts and calendar deferrals");
  t(totals.hard_conflicts===0&&Object.values(totals.mutation_disagreements).every(x=>x>0),"all seven formula mutations exposed; no hard conflict promoted");
  const clone=x=>JSON.parse(JSON.stringify(x)),reject=(fn,name)=>{let caught=false;try{fn()}catch{caught=true;}t(caught,name);};
  const bad=clone(plan);bad.quantities.find(q=>q.id==="ira_limit").amount++;
  reject(()=>createAudit(bad,files),"quantity mutation rejected");
  const bad2=clone(plan);bad2.links.find(l=>l.id==="special_override").target="pdpa_base";
  reject(()=>createAudit(bad2,files),"reference target mutation rejected");
  reject(()=>createAudit(plan,{...files,[plan.sources[0].path]:{...files[plan.sources[0].path],sha:"0".repeat(40)}}),"source substitution rejected");
  return {scope:"Pinned source review and bounded synthetic scenarios; no legal determination",verification:a.verification,tests,totals,review_packets:[
    {id:"MY-XACT-PILOT-001",classification:"apparent_cross_act_window_tension_resolved_under_stated_hypothesis",source_ids:["ira_right","ira_limit","ira_notice","mra_pending","mra_special"],link_ids:["special_override","pending_restriction"],witness,remaining:["independent legal review","current authoritative text and commencement","day counting and notice","other admissibility and claimant identity"],ir_eligible:false},
    {id:"MY-TIME-PILOT-002",classification:"conditional_extension_control",source_ids:["pdpa_base","pdpa_trigger","pdpa_notice","pdpa_partial","pdpa_extend"],link_ids:["access_extension"],result:a.pdpa({...base,day:35,route:"extension",extension_conditions:"assumed_satisfied"}),ir_eligible:false},
    {id:"MY-COUNT-PILOT-003",classification:"threshold_and_deeming_control",source_ids:["osha_count","osha_deeming"],link_ids:["deemed_compliance"],result:a.osha({...base,employees:5,gazetted:false,officer:true}),ir_eligible:false},
    {id:"MY-IDENTITY-PILOT-004",classification:"distinct_event_negative_control",source_ids:["company_return","company_exception","llp_annual","llp_first","llp_extension"],result:a.entities({...base,company_day:30,llp_day:30,incorporation_year:false,first_llp:false,extension:false}),ir_eligible:false}
  ]};
}
export {verifyPlan,createAudit,benchmark};
