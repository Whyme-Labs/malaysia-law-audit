// Compose review-only rule candidates using explicit human-authored binding plans.
// No semantic approval is inferred from successful composition.
import {signature,validateCandidate} from './binding_candidates.mjs';
import {validateModel} from './relational_ir.mjs';
function composeReviewModel(reference,plan,records){
  const fail=s=>{throw Error(s)};
  if(plan.version!==1||!Array.isArray(plan.rules)||!plan.rules.length)fail("Invalid review plan");
  validateModel(reference);
  const byId=new Map();
  for(const record of records){
    if(byId.has(record.id))fail("Duplicate candidate id");
    if(record.candidate.status==="candidate")validateCandidate(record.candidate,record.line);
    byId.set(record.id,record);
  }
  function get(id){
    const r=byId.get(id);if(!r||r.candidate.status!=="candidate")fail("Missing candidate "+id);return r;
  }
  function refText(id){
    const r=get(id),c=r.candidate;
    if(c.dependencies.length!==1)fail("Unsupported dependency count "+id);
    const s=c.spans[c.dependencies[0].span];if(!s)fail("Missing reference span");
    return r.line.slice(s.start,s.end);
  }
  const dependencies=new Map();
  for(const d of plan.dependencies){
    if(dependencies.has(d.candidate)||!d.interpretation?.trim())fail("Ambiguous dependency review");
    const a=get(d.candidate),b=get(d.target);
    if(a.candidate.source.path!==b.candidate.source.path||a.candidate.source.blob!==b.candidate.source.blob)fail("Cross-document dependency not supported");
    if(refText(d.candidate)!==d.reference)fail("Reference text mismatch");
    dependencies.set(d.candidate,d);
  }
  const oldById=new Map(reference.rules.map(r=>[r.id,r])),built=[],audit=[];
  const ruleIds=new Set();
  for(const p of plan.rules){
    if(ruleIds.has(p.id))fail("Duplicate plan rule");ruleIds.add(p.id);
    const old=oldById.get(p.id);
    if(!old||old.synthetic)fail("No reviewed scope metadata for "+p.id);
    const targetVars=new Map(p.vars.map(v=>[v.id,v.sort]));
    if(targetVars.size!==p.vars.length)fail("Duplicate target variable");
    const used=new Set(),usedExternal=new Set(),usedAliases=new Set();
    const maps=new Map();
    for(const [id,m] of Object.entries(p.bindings)){
      const c=get(id).candidate;
      const expected=c.vars.map(v=>v.id).sort();
      if(JSON.stringify(Object.keys(m).sort())!==JSON.stringify(expected)||new Set(Object.values(m)).size!==expected.length)fail("Missing or collapsed variable binding "+id);
      for(const v of c.vars)if(targetVars.get(m[v.id])!==v.sort)fail("Binding sort mismatch "+id+":"+v.id);
      maps.set(id,m);
    }
    const aliasKey=a=>a.candidate+":"+a.from;
    const aliases=new Map();
    for(const a of p.aliases||[]){
      if(aliases.has(aliasKey(a))||refText(a.candidate)!==a.reference)fail("Invalid predicate alias");
      if(!dependencies.has(a.candidate))fail("Unreviewed alias reference");
      aliases.set(aliasKey(a),a);
    }
    const external=new Set(p.external_predicates||[]);
    if(external.size!==(p.external_predicates||[]).length)fail("Duplicate external predicate");
    const externalAtom=(pred,args)=>{
      if(!external.has(pred))fail("Undeclared external predicate "+pred);
      usedExternal.add(pred);return {op:"atom",pred,args:[...args]};
    };
    function mappedExpr(id,x,env){
      const term=t=>{if(!Object.hasOwn(env,t))fail("Unbound expression variable");return env[t];};
      if(x.op==="literal")return {op:"literal",value:x.value};
      if(x.op==="atom"){
        const a=aliases.get(id+":"+x.pred);
        if(a)usedAliases.add(aliasKey(a));
        return {op:"atom",pred:a?a.to:x.pred,args:x.args.map(term)};
      }
      if(x.op==="eq")return {op:"eq",args:x.args.map(term)};
      if(x.op==="not")return {op:"not",arg:mappedExpr(id,x.arg,env)};
      if(x.op==="exists"||x.op==="forall"){
        if(Object.hasOwn(env,x.var.id)||targetVars.has(x.var.id)||Object.values(env).includes(x.var.id))fail("Quantifier capture");
        return {op:x.op,var:{...x.var},body:mappedExpr(id,x.body,{...env,[x.var.id]:x.var.id})};
      }
      if(x.op==="and"||x.op==="or")return {op:x.op,args:x.args.map(y=>mappedExpr(id,y,env))};
      fail("Unsupported candidate expression");
    }
    const component=(id,kind)=>{
      const c=get(id).candidate,m=maps.get(id);if(!m)fail("Missing explicit binding "+id);
      used.add(id);return mappedExpr(id,signature(c)[kind],m);
    };
    function condition(x){
      if(x.op==="atom")return externalAtom(x.pred,x.args);
      if(x.op==="candidate_condition")return component(x.id,"condition");
      if(x.op==="and"||x.op==="or"){
        const args=x.args.flatMap(y=>{
          const z=condition(y);
          if(y.spread===true){
            if(y.op!=="candidate_condition"||z.op!==x.op)fail("Invalid spread");
            return z.args;
          }
          return [z];
        });
        if(args.length<2)fail("Invalid composed connective");
        return {op:x.op,args};
      }
      fail("Unsupported review condition");
    }
    const primary=get(p.primary).candidate,m=maps.get(p.primary);
    if(!m||primary.kind!=="rule_candidate")fail("Primary rule candidate required");
    used.add(p.primary);
    const event=primary.events.find(x=>x.id===p.event);
    if(!event)fail("Primary event missing");
    const omitted=primary.events.filter(e=>e.id!==p.event).map(e=>e.id).sort();
    if(JSON.stringify(omitted)!==JSON.stringify((p.omitted_events||[]).slice().sort()))fail("Undeclared omitted coordinated actions");
    const when=condition(p.condition);
    let unless=component(p.primary,"exception");
    if(p.exception.kind==="supplement_same_existential"){
      if(unless.op!=="exists"||unless.var.id!==p.exception.variable||unless.body.op!=="and")fail("Expected same existential witness");
      const supplemental=externalAtom(p.exception.predicate,[unless.var.id]);
      unless={...unless,body:{op:"and",args:[unless.body.args[0],supplemental,...unless.body.args.slice(1)]}};
    }else if(p.exception.kind!=="candidate_exception")fail("Unknown exception review");
    if(used.size!==maps.size||[...maps.keys()].some(x=>!used.has(x)))fail("Unused candidate binding");
    if(usedExternal.size!==external.size||[...external].some(x=>!usedExternal.has(x)))fail("Unused external predicate");
    if(usedAliases.size!==aliases.size)fail("Unused predicate alias");
    for(const id of used){
      const c=get(id).candidate,d=dependencies.get(id);
      if(c.dependencies.length&&!d)fail("Unreviewed cross-provision dependency "+id);
      if(d){
        // External status references can point to a different candidate without
        // importing its condition. Identity links for unresolved roles must
        // instead point to an included candidate with explicit matching bindings.
        for(const v of c.vars.filter(x=>x.origin==="unresolved_reference")){
          if(!used.has(d.target))fail("Unresolved identity reference "+id);
          const target=get(d.target).candidate,m1=maps.get(id),m2=maps.get(d.target);
          if(!target.vars.some(t=>t.origin!=="unresolved_reference"&&t.sort===v.sort&&m2[t.id]===m1[v.id]))fail("Unresolved identity "+v.id);
        }
      }else if(c.vars.some(v=>v.origin==="unresolved_reference"))fail("Unbound referenced identity");
      if(!old.sources.some(sid=>{
        const s=reference.sources.find(x=>x.id===sid);
        return s&&s.path===c.source.path&&s.blob===c.source.blob&&s.lines[0]<=c.source.line&&s.lines[1]>=c.source.line;
      }))fail("Candidate source not covered by reviewed metadata "+id);
    }
    built.push({id:p.id,mode:primary.mode,vars:p.vars,event:{id:event.id,args:event.args.map(x=>m[x])},scope:old.scope,when,unless,sources:old.sources,assumption:old.assumption,synthetic:false,binding:"manual_review_only"});
    audit.push({rule:p.id,candidates:[...used].sort(),external_predicates:[...usedExternal].sort(),dependency_reviews:[...used].filter(x=>dependencies.has(x)).sort().map(x=>dependencies.get(x)),omitted_events:omitted,unresolved:candidateIssues(used),ir_eligible:false});
    function candidateIssues(ids){return [...new Set([...ids].flatMap(id=>get(id).candidate.unresolved))].sort();}
  }
  const model={...reference,rules:[...built,...reference.rules.filter(r=>r.synthetic)]};
  validateModel(model);
  return {model,audit,review_required:true,ir_eligible:false};
}
function compareRuleCores(reference,generated){
  const cores=r=>({id:r.id,mode:r.mode,vars:r.vars,event:r.event,when:r.when,unless:r.unless,scope:r.scope,sources:r.sources,synthetic:r.synthetic});
  const byId=new Map(generated.rules.map(r=>[r.id,r]));
  return reference.rules.filter(r=>!r.synthetic).map(r=>{
    const actual=byId.get(r.id);
    return {rule:r.id,exact:!!actual&&JSON.stringify(cores(r))===JSON.stringify(cores(actual))};
  });
}
export {composeReviewModel,compareRuleCores};
