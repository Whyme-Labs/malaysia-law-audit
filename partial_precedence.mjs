// v0.17-v0.19: shared completions, explicit overrides, minimum conflict certificates.
// Hypothesis-only finite semantics, never a legal priority determination.
import {validateModel,validateWorld,ground} from './relational_ir.mjs';
const check=(b,s)=>{if(!b)throw Error(s);};
const lit=value=>({op:"literal",value});
const neg=arg=>({op:"not",arg});
const and=(...args)=>({op:"and",args});
const or=(...args)=>({op:"or",args});
const compare=(a,b)=>a<b?-1:a>b?1:0;
const status=(n,total)=>n===0?"none":n===total?"certain":"possible";
const kind=(a,b)=>a==="must_not"&&b==="must"||b==="must_not"&&a==="must"?"hard_conflict":
  a==="must_not"&&b==="may"||b==="must_not"&&a==="may"?"permission_overlap":null;
const popcount=x=>{let n=0;while(x){x&=x-1;n++;}return n;};
function minimumCube(values,keys,target){
  const n=keys.length,total=2**n;
  check(n<=8&&new Set(keys).size===n&&values.length===total&&typeof target==="boolean"&&Array.from(values).every(x=>x===0||x===1),"Invalid minimum-cube input");
  const wanted=target?1:0;
  if(!values.includes(wanted))return null;
  // Exhaust every subset of unknowns by cardinality; a pattern is sufficient
  // exactly when no counterexample completion has that projection.
  for(let k=0;k<=n;k++)for(let subset=0;subset<total;subset++){
    if(popcount(subset)!==k)continue;
    const bad=new Set();
    for(let i=0;i<total;i++)if(values[i]!==wanted)bad.add(i&subset);
    for(let pattern=0;pattern<total;pattern++){
      if((pattern&subset)!==pattern||bad.has(pattern))continue;
      const facts=keys.flatMap((key,i)=>subset&(1<<i)?[{key,value:!!(pattern&(1<<i))}]:[]);
      return {facts,cardinality:k,completions:2**(n-k),minimum:"global_within_fixed_unknown_set"};
    }
  }
  throw Error("No cube despite satisfying completion");
}
function validatePolicy(v,p){
  check(p&&p.version===1&&p.status==="hypothesis_only"&&Array.isArray(p.edges)&&p.edges.length<=128,"Review-only policy required");
  const byId=new Map(v.model.rules.map(r=>[r.id,r])),pairs=new Set(),ids=new Set(),out=new Map(),indeg=new Map(v.model.rules.map(r=>[r.id,0]));
  for(const e of p.edges){
    const h=byId.get(e.higher),l=byId.get(e.lower),s=e.scope;
    check(typeof e.id==="string"&&/^[a-z][a-z0-9_]*$/.test(e.id)&&!ids.has(e.id),"Invalid override ID");
    check(h&&l&&h.id!==l.id&&h.event.id===l.event.id&&kind(h.mode,l.mode),"Override requires same event signature and opposing modes");
    const pair=JSON.stringify([h.id,l.id]);check(!pairs.has(pair),"Duplicate override");pairs.add(pair);ids.add(e.id);
    check(s&&v.day(s.from)&&s.from<=v.model.reviewed_through&&(s.until===null||v.day(s.until)&&s.until>s.from)&&Array.isArray(s.regions)&&s.regions.length&&new Set(s.regions).size===s.regions.length&&s.regions.every(x=>v.model.regions.includes(x)),"Invalid override scope");
    check(typeof e.rationale==="string"&&e.rationale.trim()&&Array.isArray(e.sources)&&new Set(e.sources).size===e.sources.length,"Missing override rationale");
    if(e.basis==="synthetic_fixture")check((h.synthetic||l.synthetic)&&e.sources.length===0,"Synthetic override requires synthetic endpoint and no claimed legal source");
    else check(e.basis==="source_linked_hypothesis"&&e.sources.length>0&&e.sources.every(x=>v.sources.has(x)),"Unpinned override hypothesis");
    if(!out.has(h.id))out.set(h.id,[]);out.get(h.id).push(l.id);indeg.set(l.id,indeg.get(l.id)+1);
  }
  // Conservative: cycles across even non-overlapping scopes are rejected.
  const order=[],queue=[...indeg].filter(([,d])=>d===0).map(([id])=>id).sort(compare);
  while(queue.length){
    const id=queue.shift();order.push(id);
    for(const l of out.get(id)||[]){indeg.set(l,indeg.get(l)-1);if(indeg.get(l)===0){queue.push(l);queue.sort(compare);}}
  }
  check(order.length===byId.size,"Cyclic override policy");
  return {order,edges:p.edges};
}
function inScope(s,w){return s.from<=w.date&&(s.until===null||w.date<s.until)&&s.regions.includes(w.region);}
function bindings(vars,domains){
  let es=[Object.create(null)];
  for(const v of vars){es=es.flatMap(e=>domains.get(v.sort).map(x=>({...e,[v.id]:x})));check(es.length<=4096,"Binding cap");}
  return es;
}
function collect(x,set,seen){
  if(seen.has(x))return;seen.add(x);
  if(x.op==="unknown")set.add(x.key);
  else if(x.op==="not")collect(x.arg,set,seen);
  else if(x.args)x.args.forEach(y=>collect(y,set,seen));
}
function evaluate(x,mask,index,memo){
  if(memo.has(x))return memo.get(x);
  let b;
  switch(x.op){
    case "literal":b=x.value;break;
    case "unknown":check(index.has(x.key),"Missing unknown fact");b=!!(mask&(1<<index.get(x.key)));break;
    case "not":b=!evaluate(x.arg,mask,index,memo);break;
    case "and":b=x.args.every(y=>evaluate(y,mask,index,memo));break;
    case "or":b=x.args.some(y=>evaluate(y,mask,index,memo));break;
    default:throw Error("Unexpected grounded operator");
  }
  memo.set(x,b);return b;
}
function describe(values,keys,certificates){
  const total=values.length,n=values.reduce((s,x)=>s+x,0);
  const row={status:status(n,total),worlds:total,true_count:n};
  if(certificates){
    row.force_true=minimumCube(values,keys,true);
    row.force_false=minimumCube(values,keys,false);
  }
  return row;
}
function assessPartial(model,world,policy,{includeSynthetic=false,unknownCap=8}={}){
  check(Number.isInteger(unknownCap)&&unknownCap>=0&&unknownCap<=8,"Unknown cap must be 0..8");
  const v=validateModel(model),w=validateWorld(v,world),p=validatePolicy(v,policy);
  const groups=new Map();let total=0;
  for(const r of model.rules){
    if(r.synthetic&&!includeSynthetic||!inScope(r.scope,w))continue;
    for(const env of bindings(r.vars,w.domains)){
      check(++total<=4096,"Instance cap");
      const event={id:r.event.id,args:r.event.args.map(k=>env[k])},key=JSON.stringify(event);
      if(!groups.has(key))groups.set(key,{event,byRule:new Map()});
      const g=groups.get(key);
      // Hidden universal bindings would make a rule/event ambiguous. Reject,
      // instead of silently choosing existential or universal aggregation.
      check(!g.byRule.has(r.id),"Ambiguous repeated rule/event binding");
      const budget={left:20000};
      g.byRule.set(r.id,{id:r.id,mode:r.mode,raw:and(ground(r.when,env,w,budget),neg(ground(r.unless,env,w,budget)))});
    }
  }
  const result=[];let effort=0,pairCount=0;
  for(const g of groups.values()){
    check(g.byRule.size<=32,"Event group cap");
    const rows=p.order.filter(id=>g.byRule.has(id)).map(id=>g.byRule.get(id));
    const edges=p.edges.filter(e=>g.byRule.has(e.higher)&&g.byRule.has(e.lower)&&inScope(e.scope,w));
    for(const r of rows){
      const blockers=edges.filter(e=>e.lower===r.id).map(e=>g.byRule.get(e.higher).effective);
      check(blockers.every(Boolean),"Override ordering failure");
      r.effective=blockers.length?and(r.raw,neg(or(...blockers))):r.raw;
      r.suppressed=and(r.raw,neg(r.effective));
    }
    const pairs=[];
    for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++){
      const a=rows[i],b=rows[j],k=kind(a.mode,b.mode);if(!k)continue;
      check(++pairCount<=4096,"Conflict pair cap");
      pairs.push({rules:[a.id,b.id].sort(compare),kind:k,raw:and(a.raw,b.raw),effective:and(a.effective,b.effective)});
    }
    const keys=new Set(),seen=new Set();
    rows.forEach(r=>collect(r.effective,keys,seen));const unknown=[...keys].sort(compare);
    const base={event:g.event,unknown_keys:unknown,active_override_edges:edges.map(e=>e.id).sort(compare),review_required:true};
    if(unknown.length>unknownCap){
      const deferred={status:"deferred",reason:"event_unknown_fact_cap"};
      result.push({...base,rules:rows.map(r=>({rule:r.id,mode:r.mode,raw:deferred,effective:deferred,suppressed:deferred})),conflicts:pairs.map(x=>({rules:x.rules,kind:x.kind,raw:deferred,effective:deferred}))});
      continue;
    }
    // Hard work cap includes pessimistic certificate search cost; never truncate
    // a minimum search and present a merely local optimum as global.
    effort+=(rows.length*3+pairs.length*2)*2**unknown.length*seen.size+pairs.length*2*4**unknown.length;
    check(effort<=50000000,"Finite evaluation budget exceeded");
    const index=new Map(unknown.map((k,i)=>[k,i])),n=2**unknown.length;
    for(const x of [...rows,...pairs]){x.rt=new Uint8Array(n);x.et=new Uint8Array(n);if(x.suppressed)x.st=new Uint8Array(n);}
    for(let m=0;m<n;m++){
      const memo=new Map();
      for(const x of [...rows,...pairs]){
        x.rt[m]=+evaluate(x.raw,m,index,memo);x.et[m]=+evaluate(x.effective,m,index,memo);
        if(x.st)x.st[m]=+evaluate(x.suppressed,m,index,memo);
      }
    }
    result.push({...base,rules:rows.map(r=>({rule:r.id,mode:r.mode,raw:describe(r.rt,unknown,false),effective:describe(r.et,unknown,false),suppressed:describe(r.st,unknown,false)})),
      conflicts:pairs.map(x=>({rules:x.rules,kind:x.kind,raw:describe(x.rt,unknown,false),effective:describe(x.et,unknown,true)}))});
  }
  return {scope:"Explicit finite partial-fact simulation and override hypotheses only",date:w.date,region:w.region,groups:result,ir_eligible:false};
}
export {assessPartial,minimumCube,validatePolicy};
