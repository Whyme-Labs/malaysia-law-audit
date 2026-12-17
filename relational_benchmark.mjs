// Synthetic exhaustive identity and quantifier regression benchmark.
import {validateModel,validateWorld,factKey,ground,truthStatus,assessModel,completeFacts} from './relational_ir.mjs';
function benchmark(model){
  const A=(pred,...args)=>({op:"atom",pred,args}),G=(op,...args)=>({op,args}),N=arg=>({op:"not",arg}),Q=(op,id,sort,body)=>({op,var:{id,sort},body}),L=value=>({op:"literal",value});
  const clone=x=>JSON.parse(JSON.stringify(x));
  const domains=x=>({...Object.fromEntries(model.sorts.map(k=>[k,[]])),...x});
  const world=(d,t,date="2026-12-09")=>({date,region:"MY",finite_domain_assumption:"explicit_closed_simulation",domains:d,facts:completeFacts(model,d,t)});
  const select=(r,id,args)=>r.instances.find(x=>x.rule===id&&JSON.stringify(x.event.args)===JSON.stringify(args))?.activation.status;
  const tests=[];
  const check=(ok,name)=>{if(!ok)throw Error("Failed: "+name);tests.push(name);};
  const throws=(fn,name)=>{let caught=false;try{fn()}catch(e){caught=true}check(caught,name);};
  validateModel(model);
  const mutatedBreach=clone(model);
  mutatedBreach.rules.find(r=>r.id==="breach_subject").when.args[1]=Q("exists","other_breach","breach",A("significant_harm","other_breach","s"));
  const mutatedReceipt=clone(model);
  mutatedReceipt.rules.find(r=>r.id==="portability_transmit").when.args[1]=Q("exists","other_request","request",A("received","c","other_request"));
  const mutatedCert=clone(model);
  mutatedCert.rules.find(r=>r.id==="plant_no_uncertified_operation").unless=G("and",Q("exists","q1","certificate",A("certificate_for","q1","p")),Q("exists","q2","certificate",A("certificate_valid","q2")),Q("exists","q3","certificate",A("eligible_issuer","q3")));
  const stats={breach:{worlds:0,ground_checks:0,baseline_disagreements:0,mutation_disagreements:0,first_witness:null},portability:{worlds:0,ground_checks:0,baseline_disagreements:0,mutation_disagreements:0,first_witness:null},certificate:{worlds:0,ground_checks:0,baseline_disagreements:0,mutation_disagreements:0,first_witness:null}};
  const bits=(n,b)=>Array.from({length:n},(_,i)=>!!((b>>>i)&1));
  const tally=(s,actual,mutant,expected,context)=>{
    s.ground_checks++;
    if(actual!==expected)s.baseline_disagreements++;
    if(mutant!==expected){s.mutation_disagreements++;if(!s.first_witness)s.first_witness={...context,expected,mutant};}
  };
  let d=domains({controller:["C1"],breach:["B1","B2"],subject:["S1"]});
  for(let mask=0;mask<16;mask++){
    const [b1,b2,h1,h2]=bits(4,mask),flags=[["reason_believe",["C1","B1"],b1],["reason_believe",["C1","B2"],b2],["significant_harm",["B1","S1"],h1],["significant_harm",["B2","S1"],h2]];
    const w=world(d,[["pdpa_breach_applies",["C1","B1"]],["pdpa_breach_applies",["C1","B2"]],...flags.filter(x=>x[2]).map(x=>x.slice(0,2))]);
    const r=assessModel(model,w),mut=assessModel(mutatedBreach,w);
    stats.breach.worlds++;
    for(const [b,belief,harm] of [["B1",b1,h1],["B2",b2,h2]]){
      const args=["C1",b,"S1"],want=belief&&harm?"certain":"none";
      tally(stats.breach,select(r,"breach_subject",args),select(mut,"breach_subject",args),want,{belief:[b1,b2],harm:[h1,h2],event:args});
      if(select(r,"breach_commissioner",["C1",b])!==(belief?"certain":"none"))throw Error("Commissioner identity failure");
    }
  }
  check(stats.breach.baseline_disagreements===0&&stats.breach.mutation_disagreements>0,"breach-specific harm and mutation");
  d=domains({controller:["C1","C2"],subject:["S1"],request:["R1","R2"]});
  for(let mask=0;mask<16;mask++){
    const [f1,f2,r1,r2]=bits(4,mask),t=[];
    for(const [req,feasible,received] of [["R1",f1,r1],["R2",f2,r2]]){
      t.push(["pdpa_request_applies",["C1",req]],["direct_request",[req,"S1","C1","C2"]],["written_electronic",[req]],["compatible",[req]]);
      if(feasible)t.push(["feasible",[req]]);if(received)t.push(["received",["C1",req]]);
    }
    const w=world(d,t),r=assessModel(model,w),mut=assessModel(mutatedReceipt,w);
    stats.portability.worlds++;
    for(const [req,feasible,received] of [["R1",f1,r1],["R2",f2,r2]]){
      const args=["C1","C2","S1",req],want=feasible&&received?"certain":"none";
      tally(stats.portability,select(r,"portability_transmit",args),select(mut,"portability_transmit",args),want,{feasible:[f1,f2],received:[r1,r2],event:args});
      if(select(r,"portability_request",["S1","C1","C2",req])!==(feasible?"certain":"none"))throw Error("Request condition failure");
    }
    if(r.instances.some(x=>x.rule==="portability_transmit"&&x.activation.status==="certain"&&(x.event.args[0]!=="C1"||x.event.args[1]!=="C2")))throw Error("Wrong controller identity");
  }
  check(stats.portability.baseline_disagreements===0&&stats.portability.mutation_disagreements>0,"request-specific receipt and mutation");
  d=domains({person:["O1"],plant:["P1"],certificate:["Q1","Q2"]});
  for(let mask=0;mask<64;mask++){
    const b=bits(6,mask),t=[["osha_applies",["O1","P1"]],["installed_27c",["P1"]]];
    for(let i=0;i<2;i++){const q="Q"+(i+1);if(b[3*i])t.push(["certificate_for",[q,"P1"]]);if(b[3*i+1])t.push(["certificate_valid",[q]]);if(b[3*i+2])t.push(["eligible_issuer",[q]]);}
    const w=world(d,t),r=assessModel(model,w),mut=assessModel(mutatedCert,w);
    stats.certificate.worlds++;
    const exception=(b[0]&&b[1]&&b[2])||(b[3]&&b[4]&&b[5]),want=exception?"none":"certain";
    tally(stats.certificate,select(r,"plant_no_uncertified_operation",["O1","P1"]),select(mut,"plant_no_uncertified_operation",["O1","P1"]),want,{certificate_relations:[b.slice(0,3),b.slice(3,6)],event:["O1","P1"]});
  }
  check(stats.certificate.baseline_disagreements===0&&stats.certificate.mutation_disagreements>0,"same certificate existential witness and mutation");
  d=domains({person:["O1"],plant:["P1","P2"],certificate:["Q1","Q2"]});
  const t=[["osha_applies",["O1","P1"]],["osha_applies",["O1","P2"]],["installed_27c",["P1"]],["installed_27c",["P2"]],["certificate_for",["Q1","P2"]],["certificate_valid",["Q1"]],["eligible_issuer",["Q1"]],["certificate_for",["Q2","P1"]],["eligible_issuer",["Q2"]],["force_operation_control",["O1","P1"]],["force_operation_control",["O1","P2"]]];
  let w=world(d,t),r=assessModel(model,w,{includeSynthetic:true});
  check(select(r,"plant_no_uncertified_operation",["O1","P1"])==="certain"&&select(r,"plant_no_uncertified_operation",["O1","P2"])==="none","certificate cannot authorize another plant");
  check(r.conflicts.filter(x=>x.coactivation.status==="certain").length===1&&r.conflicts.find(x=>x.coactivation.status==="certain").event.args[1]==="P1","exact event identity in conflict");
  check(assessModel(model,w).conflicts.length===0,"synthetic rules excluded by default");
  const unknown=clone(w);unknown.facts.find(f=>f.pred==="certificate_valid"&&f.args[0]==="Q2").value=null;
  r=assessModel(model,unknown,{includeSynthetic:true});
  check(select(r,"plant_no_uncertified_operation",["O1","P1"])==="possible","missing validity is unknown");
  check(r.conflicts.find(x=>x.event.args[1]==="P1").coactivation.status==="possible","possible joint conflict");
  const opposed=clone(model),cert=clone(opposed.rules.find(x=>x.id==="plant_no_uncertified_operation").unless);
  opposed.rules.find(x=>x.id==="synthetic_force_operation").when=cert;
  r=assessModel(opposed,unknown,{includeSynthetic:true});
  check(select(r,"plant_no_uncertified_operation",["O1","P1"])==="possible"&&select(r,"synthetic_force_operation",["O1","P1"])==="possible"&&r.conflicts.find(x=>x.event.args[1]==="P1").coactivation.status==="none","two possible rules need not be jointly possible");
  const qmodel=clone(model),qr=qmodel.rules.find(x=>x.id==="synthetic_force_operation");
  qr.when=Q("forall","other_plant","plant",Q("exists","cert","certificate",G("and",A("certificate_for","cert","other_plant"),A("certificate_valid","cert"),A("eligible_issuer","cert"))));
  check(select(assessModel(qmodel,w,{includeSynthetic:true}),qr.id,["O1","P1"])==="none","forall exists: each plant needs a witness");
  const both=clone(w);both.facts.find(f=>f.pred==="certificate_valid"&&f.args[0]==="Q2").value=true;
  check(select(assessModel(qmodel,both,{includeSynthetic:true}),qr.id,["O1","P1"])==="certain","forall exists: witnesses may differ");
  check(select(assessModel(qmodel,unknown,{includeSynthetic:true}),qr.id,["O1","P1"])==="possible","unknown quantified relation");
  const groundUnknown={op:"unknown",key:"same"};
  check(truthStatus(G("or",groundUnknown,N(groundUnknown))).status==="certain","shared unknown excluded middle");
  check(truthStatus(G("and",groundUnknown,N(groundUnknown))).status==="none","shared unknown contradiction");
  check(truthStatus(G("and",...Array.from({length:17},(_,i)=>({op:"unknown",key:"k"+i})))).status==="deferred","unknown cap fail closed");
  const empty=world(domains({person:["O1"],plant:["P1"]}),[["osha_applies",["O1","P1"]],["installed_27c",["P1"]]]);
  check(select(assessModel(model,empty),"plant_no_uncertified_operation",["O1","P1"])==="certain","empty certificate universe only under explicit closed simulation");
  check(assessModel(model,{...w,date:"2024-05-31"},{includeSynthetic:true}).instances.length===0,"pre-commencement inactive");
  throws(()=>assessModel(model,{...w,date:"2026-12-10"}),"outside reviewed horizon rejected");
  throws(()=>assessModel(model,{...w,region:"unknown"}),"unknown region rejected");
  throws(()=>assessModel(model,{...w,finite_domain_assumption:null}),"open domain rejected");
  throws(()=>assessModel(model,{...w,facts:[...w.facts,w.facts[0]]}),"duplicate fact rejected");
  throws(()=>assessModel(model,{...w,facts:[...w.facts,{pred:"certificate_for",args:["P1","Q1"],value:true}]}),"wrong fact sort rejected");
  let bad=clone(model);bad.rules[0].when=A("reason_believe","b","c");throws(()=>validateModel(bad),"wrong predicate sort rejected");
  bad=clone(model);bad.rules[0].event.args=["c","c"];throws(()=>validateModel(bad),"wrong event sort rejected");
  bad=clone(model);bad.rules[0].when=Q("exists","c","controller",A("reason_believe","c","b"));throws(()=>validateModel(bad),"shadowed variable rejected");
  bad=clone(model);bad.rules[0].when=A("reason_believe","c","unbound");throws(()=>validateModel(bad),"unbound variable rejected");
  bad=clone(model);bad.rules[0].sources=["unknown"];throws(()=>validateModel(bad),"missing provenance rejected");
  bad=clone(model);bad.rules[0].binding="automatic";throws(()=>validateModel(bad),"automatic promotion rejected");
  const totals={worlds:Object.values(stats).reduce((n,s)=>n+s.worlds,0),ground_checks:Object.values(stats).reduce((n,s)=>n+s.ground_checks,0),baseline_disagreements:Object.values(stats).reduce((n,s)=>n+s.baseline_disagreements,0),mutation_disagreements:Object.values(stats).reduce((n,s)=>n+s.mutation_disagreements,0),mutations_detected:Object.values(stats).filter(s=>s.mutation_disagreements>0).length};
  return {scope:"Synthetic finite instance experiments on manually bound statutory abstractions; not evidence of actual violations or independent legal interpretation",tests,totals,cases:stats};
}
export {benchmark};
