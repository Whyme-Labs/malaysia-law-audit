// Typed, review-only relational rule bindings; no inferred legal applicability.
function validateModel(m){
  const fail=s=>{throw Error(s)}, id=x=>typeof x==="string"&&/^[a-z][a-z0-9_]*$/i.test(x);
  const day=x=>typeof x==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(x)&&!Number.isNaN(Date.parse(x+"T00:00:00Z"))&&new Date(x+"T00:00:00Z").toISOString().slice(0,10)===x;
  if(m.version!==1||!m.corpus_revision?.match(/^[0-9a-f]{40}$/)||!day(m.reviewed_through))fail("Unpinned or invalid model");
  if(!Array.isArray(m.sorts)||!m.sorts.length||new Set(m.sorts).size!==m.sorts.length||m.sorts.some(x=>!id(x)))fail("Invalid sorts");
  if(!Array.isArray(m.regions)||!m.regions.length||new Set(m.regions).size!==m.regions.length||m.regions.some(x=>!id(x)))fail("Invalid regions");
  const sorts=new Set(m.sorts);
  const sources=new Map();
  for(const s of m.sources){
    if(!id(s.id)||sources.has(s.id)||typeof s.path!=="string"||s.path.startsWith("/")||s.path.split(/[\\/]/).includes("..")||!s.blob?.match(/^[0-9a-f]{40}$/)||!Array.isArray(s.lines)||s.lines.length!==2||!s.lines.every(Number.isInteger)||s.lines[0]<1||s.lines[1]<s.lines[0]||!s.citation)fail("Invalid source");
    sources.set(s.id,s);
  }
  const refs=x=>Array.isArray(x)&&x.length>0&&new Set(x).size===x.length&&x.every(k=>sources.has(k));
  function signatures(items,kind){
    const map=new Map();
    for(const p of items){
      if(!id(p.id)||map.has(p.id)||!Array.isArray(p.sorts)||!p.sorts.length||p.sorts.some(s=>!sorts.has(s))||!refs(p.sources)||typeof p.assumption!=="string"||!p.assumption.trim())fail("Invalid "+kind+" signature");
      map.set(p.id,p);
    }
    return map;
  }
  const predicates=signatures(m.predicates,"predicate"),events=signatures(m.events,"event");
  const extend=(env,v)=>{
    if(!v||!id(v.id)||!sorts.has(v.sort)||env.has(v.id))fail("Invalid or shadowed variable");
    const e=new Map(env);e.set(v.id,v.sort);return e;
  };
  const checkTerms=(sig,args,env)=>{
    if(!Array.isArray(args)||args.length!==sig.sorts.length||args.some((a,i)=>env.get(a)!==sig.sorts[i]))fail("Arity or sort mismatch: "+sig.id);
  };
  function expr(x,env,depth=0){
    if(depth>32||!x||typeof x!=="object")fail("Invalid expression");
    if(x.op==="literal"){if(typeof x.value!=="boolean")fail("Invalid literal");return;}
    if(x.op==="atom"){const s=predicates.get(x.pred);if(!s)fail("Unknown predicate "+x.pred);checkTerms(s,x.args,env);return;}
    if(x.op==="eq"){if(!Array.isArray(x.args)||x.args.length!==2||!env.has(x.args[0])||env.get(x.args[0])!==env.get(x.args[1]))fail("Invalid equality");return;}
    if(x.op==="not"){expr(x.arg,env,depth+1);return;}
    if(x.op==="and"||x.op==="or"){if(!Array.isArray(x.args)||x.args.length<2)fail("Invalid connective");x.args.forEach(y=>expr(y,env,depth+1));return;}
    if(x.op==="exists"||x.op==="forall"){expr(x.body,extend(env,x.var),depth+1);return;}
    fail("Unknown expression operator");
  }
  const ruleIds=new Set();
  for(const r of m.rules){
    if(!id(r.id)||ruleIds.has(r.id)||!["must","must_not","may"].includes(r.mode)||typeof r.synthetic!=="boolean"||!refs(r.sources)||typeof r.assumption!=="string"||!r.assumption.trim()||r.binding!=="manual_review_only")fail("Invalid rule "+r.id);
    ruleIds.add(r.id);
    if(!Array.isArray(r.vars)||!r.vars.length)fail("Missing explicit universal variables");
    let env=new Map();for(const v of r.vars)env=extend(env,v);
    const e=events.get(r.event?.id);if(!e)fail("Unknown event");
    checkTerms(e,r.event.args,env);
    const sc=r.scope;if(!sc||!day(sc.from)||sc.from>m.reviewed_through||sc.until!==null&&(!day(sc.until)||sc.until<=sc.from)||!Array.isArray(sc.regions)||!sc.regions.length||sc.regions.some(j=>!m.regions.includes(j)))fail("Invalid scope");
    expr(r.when,env);expr(r.unless,env);
  }
  return {model:m,predicates,events,sorts,sources,day};
}
function factKey(pred,args){return JSON.stringify([pred,...args]);}
function validateWorld(v,w){
  const fail=s=>{throw Error(s)};
  if(w.finite_domain_assumption!=="explicit_closed_simulation")fail("Finite closed domain assumption required");
  if(!v.day(w.date)||w.date>v.model.reviewed_through||!v.model.regions.includes(w.region))fail("Unknown date, jurisdiction or evidence horizon");
  if(!w.domains||Object.keys(w.domains).length!==v.sorts.size)fail("Missing or extra domain");
  const domains=new Map(),allIds=new Set();
  for(const s of v.sorts){
    const d=w.domains[s];if(!Array.isArray(d)||d.length>8||new Set(d).size!==d.length||d.some(x=>typeof x!=="string"||!x||allIds.has(x)))fail("Invalid domain "+s);
    for(const x of d)allIds.add(x);
    domains.set(s,d);
  }
  const facts=new Map();
  for(const f of w.facts){
    const p=v.predicates.get(f.pred);
    if(!p||!Array.isArray(f.args)||f.args.length!==p.sorts.length||f.args.some((x,i)=>!domains.get(p.sorts[i]).includes(x))||f.value!==null&&typeof f.value!=="boolean")fail("Invalid ground fact");
    const k=factKey(f.pred,f.args);if(facts.has(k))fail("Duplicate ground fact");facts.set(k,f.value);
  }
  return {date:w.date,region:w.region,domains,facts};
}
function assignments(vars,domains){
  let out=[{}];for(const v of vars){out=out.flatMap(e=>domains.get(v.sort).map(x=>({...e,[v.id]:x})));if(out.length>4096)throw Error("Ground instance cap exceeded");}return out;
}
function ground(expr,env,w,budget){
  if(--budget.left<0)throw Error("Ground expression cap exceeded");
  const x=expr;
  if(x.op==="literal")return x;
  if(x.op==="eq")return {op:"literal",value:env[x.args[0]]===env[x.args[1]]};
  if(x.op==="atom"){
    const key=factKey(x.pred,x.args.map(a=>env[a])),value=w.facts.get(key);
    return typeof value==="boolean"?{op:"literal",value}:{op:"unknown",key};
  }
  if(x.op==="not")return {op:"not",arg:ground(x.arg,env,w,budget)};
  if(x.op==="and"||x.op==="or")return {op:x.op,args:x.args.map(y=>ground(y,env,w,budget))};
  if(x.op==="exists"||x.op==="forall")return {op:x.op==="exists"?"or":"and",args:w.domains.get(x.var.sort).map(value=>ground(x.body,{...env,[x.var.id]:value},w,budget))};
  throw Error("Unknown expression");
}
function truthStatus(expr,cap=16){
  if(!Number.isInteger(cap)||cap<0||cap>20)throw Error("Invalid unknown-fact cap");
  const keys=new Set();
  function collect(x){if(x.op==="unknown")keys.add(x.key);else if(x.op==="not")collect(x.arg);else if(x.args)x.args.forEach(collect);}
  collect(expr);const unknown=[...keys].sort();
  if(unknown.length>cap)return {status:"deferred",unknown:unknown.length,reason:"unknown_fact_cap"};
  const index=new Map(unknown.map((k,i)=>[k,i]));
  function compile(x){
    if(x.op==="literal")return ()=>x.value;
    if(x.op==="unknown"){const i=index.get(x.key);return b=>((b>>>i)&1)===1;}
    if(x.op==="not"){const g=compile(x.arg);return b=>!g(b);}
    const gs=x.args.map(compile);return x.op==="and"?b=>gs.every(g=>g(b)):b=>gs.some(g=>g(b));
  }
  const evalBits=compile(expr),worlds=2**unknown.length;
  let count=0,yes=null,no=null;
  const witness=mask=>Object.fromEntries(unknown.map((k,i)=>[k,!!((mask>>>i)&1)]));
  for(let b=0;b<worlds;b++){if(evalBits(b)){count++;if(yes===null)yes=witness(b);}else if(no===null)no=witness(b);}
  return {status:count===worlds?"certain":count?"possible":"none",unknown:unknown.length,worlds,true_count:count,witness:yes,counterexample:no};
}
function assessModel(model,world,{includeSynthetic=false,unknownCap=16}={}){
  const v=validateModel(model),w=validateWorld(v,world);
  const instances=[],conflicts=[],groups=new Map();
  let total=0;
  for(const r of model.rules){
    if(r.synthetic&&!includeSynthetic)continue;
    if(w.date<r.scope.from||r.scope.until!==null&&w.date>=r.scope.until||!r.scope.regions.includes(w.region))continue;
    for(const env of assignments(r.vars,w.domains)){
      if(++total>4096)throw Error("Total instance cap exceeded");
      const budget={left:20000};
      const expr={op:"and",args:[ground(r.when,env,w,budget),{op:"not",arg:ground(r.unless,env,w,budget)}]};
      const event={id:r.event.id,args:r.event.args.map(k=>env[k])};
      const row={rule:r.id,mode:r.mode,event,binding:env,activation:truthStatus(expr,unknownCap),review_required:true,ir_eligible:false};
      instances.push(row);
      const k=JSON.stringify(event);if(!groups.has(k))groups.set(k,[]);groups.get(k).push({row,expr});
    }
  }
  let compared=0;
  for(const group of groups.values()){
    for(let i=0;i<group.length;i++)for(let j=i+1;j<group.length;j++){
      const a=group[i],b=group[j],modes=new Set([a.row.mode,b.row.mode]);
      const kind=modes.has("must_not")&&modes.has("must")?"hard_conflict":modes.has("must_not")&&modes.has("may")?"permission_overlap":null;
      if(!kind)continue;
      if(++compared>4096)throw Error("Conflict pair cap exceeded");
      conflicts.push({rules:[a.row.rule,b.row.rule],event:a.row.event,kind,coactivation:truthStatus({op:"and",args:[a.expr,b.expr]},unknownCap),review_required:true});
    }
  }
  return {scope:"Explicit finite simulation, manually bound rule abstractions; not a legal determination",date:w.date,region:w.region,instances,conflicts,ir_eligible:false};
}
function completeFacts(model,domains,trueFacts){
  const selected=new Set(trueFacts.map(([p,args])=>factKey(p,args))),facts=[];
  for(const p of model.predicates){
    const vars=p.sorts.map((sort,i)=>({id:"x"+i,sort}));
    for(const env of assignments(vars,new Map(Object.entries(domains)))){
      const args=vars.map(v=>env[v.id]),key=factKey(p.id,args);
      facts.push({pred:p.id,args,value:selected.has(key)});selected.delete(key);
    }
  }
  if(selected.size)throw Error("Unknown true fact in fixture");
  return facts;
}
export {validateModel,validateWorld,factKey,ground,truthStatus,assessModel,completeFacts};
