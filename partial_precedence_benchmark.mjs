// Independent finite reference checks for partial facts, override policy and certificates.
import {assessPartial,minimumCube} from './partial_precedence.mjs';
import {assessModel,completeFacts,factKey} from './relational_ir.mjs';
const copy=x=>JSON.parse(JSON.stringify(x));
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const empty={version:1,status:"hypothesis_only",edges:[]};
const date="2026-12-09";
function benchmark(model){
  const tests=[];
  const check=(b,m)=>{if(!b)throw Error(m);};
  const test=(b,m)=>{check(b,m);tests.push(m);};
  const throws=(f,m)=>{let b=false;try{f()}catch{b=true;}test(b,m);};
  const domains=d=>({...Object.fromEntries(model.sorts.map(s=>[s,[]])),...d});
  const world=(m,d,truth,partial=[])=>{
    const u=new Map(partial.map(([p,args,value])=>[factKey(p,args),value]));
    return {date,region:"MY",finite_domain_assumption:"explicit_closed_simulation",domains:d,
      facts:completeFacts(m,d,truth).map(f=>({...f,value:u.has(factKey(f.pred,f.args))?u.get(factKey(f.pred,f.args)):f.value}))};
  };
  const ternary=(n,k)=>Array.from({length:n},()=>{const v=k%3;k=Math.floor(k/3);return [null,false,true][v];});
  function completions(a){
    const out=[];function walk(i,b){if(i===a.length){out.push(b);return;}for(const x of a[i]===null?[false,true]:[a[i]])walk(i+1,[...b,x]);}walk(0,[]);return out;
  }
  function expected(vals){
    const count=vals.filter(Boolean).length;return {status:count===0?"none":count===vals.length?"certain":"possible",worlds:vals.length,true_count:count};
  }
  function compare(row,vals,label){const e=expected(vals);check(Object.keys(e).every(k=>row[k]===e[k]),label+": "+JSON.stringify({row,e}));}
  const totals={certificate_partial_states:0,certificate_completion_checks:0,legacy_status_checks:0,minimum_cardinality_checks:0,cube_completions_checked:0,override_partial_states:0,override_completion_checks:0,override_rule_checks:0,override_conflict_checks:0,all_boolean_functions:0,boolean_minimum_checks:0,mutation_disagreements:{missing_override:0,raw_blocker:0,unknown_false:0,permission_as_obligation:0}};
  const d=domains({person:["O1"],plant:["P1"],certificate:["Q1","Q2"]});
  const names=["Q1","Q2"].flatMap(q=>[["certificate_for",[q,"P1"]],["certificate_valid",[q]],["eligible_issuer",[q]]]);
  const key=names.map(([p,a])=>factKey(p,a));
  const force=[["osha_applies",["O1","P1"]],["installed_27c",["P1"]],["force_operation_control",["O1","P1"]]];
  const prohibited=b=>!(b.slice(0,3).every(Boolean)||b.slice(3).every(Boolean));
  const group=(r,args)=>r.groups.find(g=>g.event.id==="operate_plant"&&same(g.event.args,args));
  const conflict=(g,a,b)=>g.conflicts.find(x=>x.rules.includes(a)&&x.rules.includes(b));
  const certMin=(a,target)=>{
    const blocks=[a.slice(0,3),a.slice(3,6)];
    if(target){
      if(blocks.some(b=>b.every(x=>x===true)))return null;
      return blocks.filter(b=>!b.includes(false)).length;
    }
    const options=blocks.filter(b=>!b.includes(false)).map(b=>b.filter(x=>x===null).length);
    return options.length?Math.min(...options):null;
  };
  const examples={};
  function verifyCube(cube,a,keys,fn,target,minimum){
    totals.minimum_cardinality_checks++;
    if(minimum===null){check(cube===null,"Unexpected sufficient assignment");return;}
    check(cube&&cube.cardinality===minimum&&cube.facts.length===minimum,"Nonminimum certificate");
    const b=a.slice(),seen=new Set();
    for(const f of cube.facts){const i=keys.indexOf(f.key);check(i>=0&&b[i]===null&&!seen.has(i)&&typeof f.value==="boolean","Invalid certificate fact");b[i]=f.value;seen.add(i);}
    const cs=completions(b);check(cs.length===cube.completions,"Wrong certificate completion count");
    for(const x of cs){totals.cube_completions_checked++;check(fn(x)===target,"Insufficient certificate");}
  }
  for(let t=0;t<3**6;t++){
    const a=ternary(6,t),cs=completions(a),vals=cs.map(prohibited);
    const w=world(model,d,force,names.map(([p,args],i)=>[p,args,a[i]]));
    const r=assessPartial(model,w,empty,{includeSynthetic:true}),g=group(r,["O1","P1"]);
    const row=conflict(g,"plant_no_uncertified_operation","synthetic_force_operation");
    check(row.kind==="hard_conflict","Conflict kind");
    compare(row.effective,vals,"certificate conflict");
    const legacy=assessModel(model,w,{includeSynthetic:true}).conflicts.find(x=>x.event.id==="operate_plant");
    check(legacy.coactivation.status===row.effective.status,"Legacy mismatch");
    totals.legacy_status_checks++;totals.certificate_partial_states++;totals.certificate_completion_checks+=cs.length;
    verifyCube(row.effective.force_true,a,key,prohibited,true,certMin(a,true));
    verifyCube(row.effective.force_false,a,key,prohibited,false,certMin(a,false));
    if(t===0)examples.all_certificate_facts_unknown=row.effective;
    if(a.includes(null)&&expected(vals).status==="possible")totals.mutation_disagreements.unknown_false++;
  }
  test(totals.certificate_partial_states===729&&totals.certificate_completion_checks===4096,"all ternary two-certificate fact states");
  test(totals.legacy_status_checks===729,"legacy partial-fact classification agreement");
  test(examples.all_certificate_facts_unknown.force_true.cardinality===2&&examples.all_certificate_facts_unknown.force_false.cardinality===3,"certificate minimum 2 to force prohibition, 3 to exclude");
  // Synthetic four-rule chain with explicit policy: A overrides B; B overrides C.
  // C is prohibited; A is prohibited; B is mandatory; D is permission.
  // D is independent and intentionally creates residual permission overlaps.
  const m=copy(model),template=copy(m.rules.find(r=>r.id==="synthetic_force_operation")),sig=copy(m.predicates.find(p=>p.id==="force_operation_control"));
  const ids=["a_stop","b_order","c_ban","d_permission"],modes=["must_not","must","must_not","may"];
  m.rules=ids.map((id,i)=>({...copy(template),id,mode:modes[i],when:{op:"atom",pred:"test_"+id,args:["o","p"]},assumption:"Synthetic precedence fixture, no legislative assertion"}));
  for(const id of ids)m.predicates.push({...copy(sig),id:"test_"+id,assumption:"Synthetic Boolean fixture; inherited source metadata is not evidence of this predicate"});
  const sc={from:"2026-01-01",until:null,regions:["MY"]};
  const edge=(id,higher,lower)=>({id,higher,lower,scope:copy(sc),basis:"synthetic_fixture",sources:[],rationale:"Explicit synthetic policy assumption"});
  const p={...empty,edges:[edge("a_over_b",ids[0],ids[1]),edge("b_over_c",ids[1],ids[2])]};
  const dom=domains({person:["O1"],plant:["P1"]}),args=["O1","P1"],keys=ids.map(id=>factKey("test_"+id,args));
  const ref=b=>[b[0],b[1]&&!b[0],b[2]&&!(b[1]&&!b[0]),b[3]];
  const combos=[[0,1],[0,3],[1,2],[2,3]];
  function independentMin(a,fn,target){
    // Enumerate each ternary refinement independently of the engine's
    // bit-projection algorithm, and minimize the number of newly fixed facts.
    const u=a.map((x,i)=>x===null?i:-1).filter(i=>i>=0);let best=Infinity;
    for(let k=0;k<3**u.length;k++){
      const t=ternary(u.length,k),b=a.slice();u.forEach((i,j)=>b[i]=t[j]);
      const cost=t.filter(x=>x!==null).length;
      if(cost<best&&completions(b).every(x=>fn(x)===target))best=cost;
    }
    return Number.isFinite(best)?best:null;
  }
  for(let t=0;t<3**4;t++){
    const a=ternary(4,t),cs=completions(a),rs=cs.map(ref);
    const w=world(m,dom,[],ids.map((id,i)=>["test_"+id,args,a[i]])),g=group(assessPartial(m,w,p,{includeSynthetic:true}),args);
    totals.override_partial_states++;totals.override_completion_checks+=cs.length;
    for(let i=0;i<4;i++){
      const row=g.rules.find(r=>r.rule===ids[i]);
      compare(row.raw,cs.map(x=>x[i]),"raw activation");compare(row.effective,rs.map(x=>x[i]),"effective activation");
      compare(row.suppressed,cs.map((x,j)=>x[i]&&!rs[j][i]),"suppression");
      totals.override_rule_checks+=3;
    }
    for(const [i,j] of combos){
      const row=conflict(g,ids[i],ids[j]),fn=b=>{const x=ref(b);return x[i]&&x[j];};
      compare(row.raw,cs.map(x=>x[i]&&x[j]),"raw conflict");compare(row.effective,cs.map(fn),"effective conflict");
      check(row.kind===(j===3?"permission_overlap":"hard_conflict"),"Permission misclassified");
      totals.override_conflict_checks+=2;
      for(const target of [true,false])verifyCube(target?row.effective.force_true:row.effective.force_false,a,keys,fn,target,independentMin(a,fn,target));
    }
    if(t===0)examples.unknown_override_chain=g.conflicts.map(x=>({rules:x.rules,kind:x.kind,effective:x.effective}));
    for(const b of cs){
      const q=ref(b);
      if(b[1]!==q[1])totals.mutation_disagreements.missing_override++;
      if((b[2]&&!b[1])!==q[2])totals.mutation_disagreements.raw_blocker++;
      if(q[0]&&q[3]||q[2]&&q[3])totals.mutation_disagreements.permission_as_obligation++;
    }
  }
  test(totals.override_partial_states===81&&totals.override_completion_checks===256,"all ternary four-rule override states");
  test(Object.values(totals.mutation_disagreements).every(x=>x>0),"four negative-control mutation families exposed by reference oracle");
  const allTrue=world(m,dom,ids.map(id=>["test_"+id,args]));
  const active=group(assessPartial(m,allTrue,p,{includeSynthetic:true}),args);
  test(active.rules.find(r=>r.rule===ids[2]).effective.status==="certain","effective blocker chain: suppressed B cannot suppress C");
  test(conflict(active,ids[0],ids[3]).kind==="permission_overlap","permission overlap not hard conflict");
  test(group(assessPartial(m,{...allTrue,date:"2025-12-31"},p,{includeSynthetic:true}),args).active_override_edges.length===0,"pre-commencement override inactive");
  const timed=copy(p);timed.edges[0].scope.until="2026-12-09";
  test(!group(assessPartial(m,allTrue,timed,{includeSynthetic:true}),args).active_override_edges.includes("a_over_b"),"exclusive end date");
  const regions=copy(m);regions.regions.push("OTHER");for(const r of regions.rules)r.scope.regions.push("OTHER");
  test(group(assessPartial(regions,{...allTrue,region:"OTHER"},p,{includeSynthetic:true}),args).active_override_edges.length===0,"territorial override isolated");
  const two=domains({person:["O1"],plant:["P1","P2"]});
  const w2=world(m,two,[["test_a_stop",args],["test_b_order",["O1","P2"]],["test_c_ban",["O1","P2"]]]);
  const r2=assessPartial(m,w2,p,{includeSynthetic:true});
  test(group(r2,["O1","P2"]).rules.find(r=>r.rule===ids[1]).effective.status==="certain","override never crosses event identity");
  test(assessPartial(m,allTrue,p).groups.length===0,"synthetic rules excluded by default");
  const unknown=world(m,dom,[],ids.map(id=>["test_"+id,args,null]));
  test(group(assessPartial(m,unknown,p,{includeSynthetic:true,unknownCap:3}),args).conflicts.every(r=>r.effective.status==="deferred"),"unknown cap defers rather than assumes false");
  const missing=copy(unknown);missing.facts=missing.facts.filter(f=>f.pred!=="test_a_stop");
  test(same(assessPartial(m,missing,p,{includeSynthetic:true}),assessPartial(m,unknown,p,{includeSynthetic:true})),"absent fact equivalent to explicit unknown");
  const opposite=copy(m);opposite.rules[1].when={op:"not",arg:copy(opposite.rules[0].when)};
  const gOpp=group(assessPartial(opposite,unknown,empty,{includeSynthetic:true}),args);
  test(gOpp.rules.find(r=>r.rule===ids[0]).effective.status==="possible"&&gOpp.rules.find(r=>r.rule===ids[1]).effective.status==="possible"&&conflict(gOpp,ids[0],ids[1]).effective.status==="none","possible rules need not be jointly possible");
  const cyc={...p,edges:[...p.edges,edge("b_over_a",ids[1],ids[0])]};
  throws(()=>assessPartial(m,allTrue,cyc,{includeSynthetic:true}),"cycle rejected");
  throws(()=>assessPartial(m,allTrue,{...p,status:"verified"},{includeSynthetic:true}),"legal approval assertion rejected");
  const duplicate=copy(p);duplicate.edges.push({...duplicate.edges[0],id:"dup"});
  throws(()=>assessPartial(m,allTrue,duplicate,{includeSynthetic:true}),"duplicate override rejected");
  const bad=copy(p);bad.edges[0].sources=["missing"];bad.edges[0].basis="source_linked_hypothesis";
  throws(()=>assessPartial(m,allTrue,bad,{includeSynthetic:true}),"unpinned override rejected");
  const wrong=copy(p);wrong.edges[0].lower=ids[2];
  throws(()=>assessPartial(m,allTrue,wrong,{includeSynthetic:true}),"same-mode override rejected");
  const hidden=copy(m);hidden.rules[0].vars.push({id:"hidden",sort:"plant"});
  throws(()=>assessPartial(hidden,w2,empty,{includeSynthetic:true}),"ambiguous hidden event binding rejected");
  throws(()=>assessPartial(m,allTrue,p,{includeSynthetic:true,unknownCap:9}),"out-of-range cap rejected");
  // Exhaust all Boolean truth tables on 3 variables, both desired values.
  const ks=["x","y","z"],unknowns=[null,null,null];
  for(let mask=0;mask<256;mask++){
    const values=Uint8Array.from({length:8},(_,i)=>(mask>>>i)&1);
    const fn=b=>!!values[b.reduce((a,x,i)=>a+(x?1<<i:0),0)];
    for(const target of [false,true]){
      const cube=minimumCube(values,ks,target),min=independentMin(unknowns,fn,target);
      verifyCube(cube,unknowns,ks,fn,target,min);totals.boolean_minimum_checks++;
    }
    totals.all_boolean_functions++;
  }
  test(totals.all_boolean_functions===256&&totals.boolean_minimum_checks===512,"all 3-variable Boolean functions independently minimize both values");
  return {scope:"Finite closed synthetic partial-fact and override experiments; no legal or Lean-kernel validation",tests,totals,examples};
}
export {benchmark};
