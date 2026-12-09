// Review-only finite relational proof export. No automatic legal approval.
import {validateModel,assessModel,completeFacts,factKey} from './relational_ir.mjs';

const fail=m=>{throw Error(m);};
const check=(b,m)=>{if(!b)fail(m);};
const L=value=>({op:"literal",value}), V=name=>({op:"var",name});
const N=arg=>({op:"not",arg}), G=(op,...args)=>({op,args});
const A=(pred,...args)=>({op:"atom",pred,args});
const Q=(op,id,sort,body)=>({op,var:{id,sort},body});
const clone=x=>JSON.parse(JSON.stringify(x));
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function evaluate(x,bits){
  switch(x.op){
    case "literal":return x.value;
    case "var":check(Object.hasOwn(bits,x.name),"Unbound Boolean");return bits[x.name];
    case "not":return !evaluate(x.arg,bits);
    case "and":return x.args.every(y=>evaluate(y,bits));
    case "or":return x.args.some(y=>evaluate(y,bits));
    default:fail("Unknown Boolean operator");
  }
}
function leanExpr(x){
  switch(x.op){
    case "literal":return x.value?"true":"false";
    case "var":check(/^b[0-9]+$/.test(x.name),"Unsafe Lean variable");return x.name;
    case "not":return "(!"+leanExpr(x.arg)+")";
    case "and":case "or":return x.args.length?"("+x.args.map(leanExpr).join(x.op==="and"?" && ":" || ")+")":(x.op==="and"?"true":"false");
    default:fail("Unknown Boolean operator");
  }
}
// This translator does not call the relational evaluator's grounding implementation.
// Unlisted facts are false ONLY for the explicitly complete synthetic worlds below.
function translate(x,env,fixture,budget={left:20000}){
  check(--budget.left>=0,"Translation budget exhausted");
  const term=id=>{check(Object.hasOwn(env,id),"Unbound relational variable");return env[id];};
  switch(x.op){
    case "literal":return L(x.value);
    case "eq":return L(term(x.args[0])===term(x.args[1]));
    case "atom":return fixture.atoms.get(factKey(x.pred,x.args.map(term)))||L(false);
    case "not":return N(translate(x.arg,env,fixture,budget));
    case "and":case "or":return G(x.op,...x.args.map(y=>translate(y,env,fixture,budget)));
    case "exists":case "forall":{
      check(Object.hasOwn(fixture.domains,x.var.sort),"Missing finite sort");
      return G(x.op==="exists"?"or":"and",...fixture.domains[x.var.sort].map(v=>translate(x.body,{...env,[x.var.id]:v},fixture,budget)));
    }
    default:fail("Unknown relational operator");
  }
}
function activation(model,fixture,id,args){
  const r=model.rules.find(r=>r.id===id);
  check(r&&r.scope.from<=fixture.date&&(r.scope.until===null||fixture.date<r.scope.until)&&r.scope.regions.includes(fixture.region),"Inactive or missing rule");
  check(args.length===r.event.args.length,"Wrong event arity");
  const env=Object.create(null);
  r.event.args.forEach((v,i)=>{
    check(!Object.hasOwn(env,v)||env[v]===args[i],"Inconsistent repeated event variable");
    env[v]=args[i];
  });
  check(r.vars.every(v=>Object.hasOwn(env,v.id)&&fixture.domains[v.sort].includes(env[v.id])),"Unbound or ill-typed fixture event");
  return G("and",translate(r.when,env,fixture),N(translate(r.unless,env,fixture)));
}
function fixture(model,name,domains,constants,variables){
  const d={...Object.fromEntries(model.sorts.map(s=>[s,[]])),...domains};
  check(variables.length<=8,"Too many Boolean dimensions");
  const atoms=new Map(),names=variables.map((_,i)=>"b"+i);
  for(const [p,a,value] of [...constants.map(([p,a])=>[p,a,L(true)]),...variables.map(([p,a],i)=>[p,a,V(names[i])])]){
    const k=factKey(p,a);check(!atoms.has(k),"Duplicate symbolic fact");atoms.set(k,value);
  }
  // Validate ground predicate names, arity and domain membership, even when false.
  completeFacts(model,d,[...constants,...variables]);
  return {name,domains:d,constants,variables,names,atoms,date:"2026-12-09",region:"MY"};
}
function world(model,f,bits){
  return {date:f.date,region:f.region,finite_domain_assumption:"explicit_closed_simulation",domains:f.domains,
    facts:completeFacts(model,f.domains,[...f.constants,...f.variables.filter((_,i)=>bits[f.names[i]])])};
}
function select(report,id,args){
  const rows=report.instances.filter(r=>r.rule===id&&eq(r.event.args,args));
  check(rows.length===1,"Non-unique evaluator event: "+id);
  const status=rows[0].activation.status;check(status==="certain"||status==="none","Non-total fixture");return status==="certain";
}
function selectConflict(report,ids,args){
  const rows=report.conflicts.filter(r=>r.kind==="hard_conflict"&&eq(r.rules.slice().sort(),ids.slice().sort())&&eq(r.event.args,args));
  check(rows.length===1,"Non-unique evaluator conflict");
  const status=rows[0].coactivation.status;check(status==="certain"||status==="none","Non-total conflict fixture");return status==="certain";
}
function generate(model){
  validateModel(model);
  const scenarios=[],claims=[],mutants=[];
  const add=(f,name,id,args,expected,variant=model)=>{
    const actual=activation(variant,f,id,args);
    claims.push({f,name,id,args,expected,actual,variant,kind:"activation"});
    return actual;
  };
  const mutation=(f,name,id,args,expected,variant)=>{
    validateModel(variant);
    mutants.push({f,name,id,args,expected,actual:activation(variant,f,id,args),variant});
  };
  const b=fixture(model,"breach",{controller:["C1"],breach:["B1","B2"],subject:["S1"]},
    [["pdpa_breach_applies",["C1","B1"]],["pdpa_breach_applies",["C1","B2"]]],
    [["reason_believe",["C1","B1"]],["reason_believe",["C1","B2"]],["significant_harm",["B1","S1"]],["significant_harm",["B2","S1"]]]);
  scenarios.push(b);
  const bm=clone(model);
  bm.rules.find(r=>r.id==="breach_subject").when.args[1]=Q("exists","other_breach","breach",A("significant_harm","other_breach","s"));
  for(let i=0;i<2;i++){
    const breach="B"+(i+1),belief=V("b"+i),harm=V("b"+(i+2)),args=["C1",breach,"S1"],want=G("and",belief,harm);
    add(b,"commissioner_"+i,"breach_commissioner",["C1",breach],belief);
    add(b,"subject_"+i,"breach_subject",args,want);
    mutation(b,"wrong_breach_"+i,"breach_subject",args,want,bm);
  }
  const constants=[];
  for(const r of ["R1","R2"])constants.push(["pdpa_request_applies",["C1",r]],["direct_request",[r,"S1","C1","C2"]],["written_electronic",[r]],["compatible",[r]]);
  const p=fixture(model,"portability",{controller:["C1","C2"],subject:["S1"],request:["R1","R2"]},constants,
    [["feasible",["R1"]],["feasible",["R2"]],["received",["C1","R1"]],["received",["C1","R2"]]]);
  scenarios.push(p);
  const pm=clone(model);
  pm.rules.find(r=>r.id==="portability_transmit").when.args[1]=Q("exists","other_request","request",A("received","c","other_request"));
  for(let i=0;i<2;i++)for(let c=1;c<=2;c++)for(let d=1;d<=2;d++){
    const r="R"+(i+1),from="C"+c,to="C"+d,ok=c===1&&d===2,feasible=V("b"+i),received=V("b"+(i+2));
    add(p,"request_"+i+"_"+c+"_"+d,"portability_request",["S1",from,to,r],ok?feasible:L(false));
    const args=[from,to,"S1",r],want=ok?G("and",feasible,received):L(false);
    add(p,"transmit_"+i+"_"+c+"_"+d,"portability_transmit",args,want);
    if(ok)mutation(p,"wrong_request_"+i,"portability_transmit",args,want,pm);
  }
  const c=fixture(model,"certificate",{person:["O1"],plant:["P1"],certificate:["Q1","Q2"]},
    [["osha_applies",["O1","P1"]],["installed_27c",["P1"]]],
    ["Q1","Q2"].flatMap(q=>[["certificate_for",[q,"P1"]],["certificate_valid",[q]],["eligible_issuer",[q]]]));
  scenarios.push(c);
  const cm=clone(model);
  cm.rules.find(r=>r.id==="plant_no_uncertified_operation").unless=G("and",
    Q("exists","q1","certificate",A("certificate_for","q1","p")),
    Q("exists","q2","certificate",A("certificate_valid","q2")),
    Q("exists","q3","certificate",A("eligible_issuer","q3")));
  const want=N(G("or",G("and",V("b0"),V("b1"),V("b2")),G("and",V("b3"),V("b4"),V("b5"))));
  add(c,"same_certificate","plant_no_uncertified_operation",["O1","P1"],want);
  mutation(c,"split_certificate","plant_no_uncertified_operation",["O1","P1"],want,cm);
  const t=fixture(model,"two_plants",{person:["O1"],plant:["P1","P2"],certificate:["Q1","Q2"]},
    ["P1","P2"].flatMap((plant,i)=>[["osha_applies",["O1",plant]],["installed_27c",[plant]],["certificate_for",["Q"+(i+1),plant]],["eligible_issuer",["Q"+(i+1)]],["force_operation_control",["O1",plant]]]),
    [["certificate_valid",["Q1"]],["certificate_valid",["Q2"]]]);
  scenarios.push(t);
  const tm=clone(model);
  tm.rules.find(r=>r.id==="synthetic_force_operation").when=Q("forall","other_plant","plant",Q("exists","cert","certificate",G("and",A("certificate_for","cert","other_plant"),A("certificate_valid","cert"),A("eligible_issuer","cert"))));
  validateModel(tm);
  for(let i=0;i<2;i++){
    const args=["O1","P"+(i+1)],expected=N(V("b"+i));
    const actual=add(t,"plant_"+i,"plant_no_uncertified_operation",args,expected);
    const ids=["plant_no_uncertified_operation","synthetic_force_operation"];
    claims.push({f:t,name:"joint_conflict_"+i,ids,args,expected,actual:G("and",actual,activation(model,t,ids[1],args)),variant:model,kind:"conflict"});
    add(t,"all_plants_"+i,"synthetic_force_operation",args,G("and",V("b0"),V("b1")),tm);
  }
  const counts={scenarios:scenarios.length,worlds:0,claim_formulas:claims.length,claim_comparisons:0,evaluator_disagreements:0,reference_disagreements:0,mutation_formulas:mutants.length,mutation_comparisons:0,mutation_disagreements:0,mutation_witnesses:0};
  const witnesses=[],byMutation=new Map(),details=[];
  for(const f of scenarios){
    const local=claims.filter(x=>x.f===f),ms=mutants.filter(x=>x.f===f);
    const row={scenario:f.name,worlds:2**f.names.length,claims:local.length,comparisons:0,mutation_disagreements:0};
    for(let mask=0;mask<row.worlds;mask++){
      const bits=Object.fromEntries(f.names.map((n,i)=>[n,!!((mask>>>i)&1)]));
      const w=world(model,f,bits),cache=new Map();
      const report=m=>{if(!cache.has(m))cache.set(m,assessModel(m,w,{includeSynthetic:true}));return cache.get(m);};
      counts.worlds++;
      for(const k of local){
        const a=evaluate(k.actual,bits),e=evaluate(k.expected,bits);
        const got=k.kind==="conflict"?selectConflict(report(k.variant),k.ids,k.args):select(report(k.variant),k.id,k.args);
        counts.claim_comparisons++;row.comparisons++;
        if(a!==e)counts.reference_disagreements++;
        if(a!==got)counts.evaluator_disagreements++;
      }
      for(const k of ms){
        const a=evaluate(k.actual,bits),e=evaluate(k.expected,bits),got=select(report(k.variant),k.id,k.args);
        counts.mutation_comparisons++;
        if(a!==got)counts.evaluator_disagreements++;
        if(a!==e){
          counts.mutation_disagreements++;row.mutation_disagreements++;
          if(!byMutation.has(k.name)){byMutation.set(k.name,{name:k.name,bits,expected:e,mutant:a});}
        }
      }
    }
    details.push(row);
  }
  check(counts.reference_disagreements===0&&counts.evaluator_disagreements===0,"Proof translation or reference disagreement");
  for(const k of mutants){
    const w=byMutation.get(k.name);check(w,"Undetected mutation "+k.name);witnesses.push(w);
  }
  counts.mutation_witnesses=witnesses.length;
  // Kernel-checkable expressions come from ASTs, not from evaluated truth-table results.
  const lines=["/- Generated from the review-only relational IR. Finite closed fixtures only.","   These conditional equalities do not prove legal interpretation or unbounded semantics. -/","namespace MalaysiaLawRelational",""];
  for(const k of claims){
    check(/^[a-z][a-z0-9_]*$/.test(k.name),"Unsafe theorem name");
    lines.push("theorem "+k.name+" ("+k.f.names.join(" ")+" : Bool) :",
      "    "+leanExpr(k.actual)+" = "+leanExpr(k.expected)+" := by",
      "  "+k.f.names.map(n=>"cases "+n).join(" <;> ")+" <;> rfl","");
  }
  function substitute(x,bits){
    if(x.op==="var")return L(bits[x.name]);
    if(x.op==="literal")return x;
    if(x.op==="not")return N(substitute(x.arg,bits));
    return G(x.op,...x.args.map(y=>substitute(y,bits)));
  }
  for(const k of mutants){
    const w=byMutation.get(k.name);
    lines.push("theorem mutation_"+k.name+" :",
      "    "+leanExpr(substitute(k.actual,w.bits))+" ≠ "+leanExpr(substitute(k.expected,w.bits))+" := by decide","");
  }
  lines.push("end MalaysiaLawRelational","");
  return {lean:lines.join("\n"),report:{scope:"Finite synthetic symbolic fixtures; manually bound review-only semantics; not legal or unbounded-domain proof",counts,scenarios:details,witnesses,kernel_status:"not_executed_by_generator"}};
}
export {generate};
