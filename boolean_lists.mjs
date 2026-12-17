// Review-only Boolean list skeletons. Source atoms are opaque, not legal facts.
import {parseProvisionCase} from './clause_tree_case.mjs';
function reconstructList(text, anchorLine){
  // List structure only: no permission, obligation, exception priority or atom meaning inferred.
  const p=parseProvisionCase(text),lines=text.split(/\r?\n/);
  const refuse=(reason,detail={})=>({status:"deferred",reason,detail,ir_eligible:false});
  if(!p.supported)return refuse("unsupported_provision");
  if(p.issues.length)return refuse("structural_issues",{issues:p.issues});
  const anchor=p.rows.find(r=>r.line===anchorLine);
  if(!anchor||anchor.flags.some(f=>["illustrative_context","appended_note_context"].includes(f)))return refuse("unsupported_anchor");
  const byId=new Map(p.nodes.map(n=>[n.id,n]));
  const node=byId.get(anchor.node);
  const kinds=new Set(["paragraph","subparagraph","subsubparagraph"]);
  const isDeleted=n=>!n.children.length&&n.segments.length===1&&/^\s*\([a-z0-9]+\)\s*\((?:Deleted|Repealed|Omitted|Revoked)(?:\s+by\b[^)]*)?\)\.?\s*$/i.test(lines[n.segments[0].line-1]);
  const failure=(reason,detail)=>{throw {reason,detail}};
  const terminal=n=>Math.max(...n.segments.map(x=>x.line),...n.children.map(id=>terminal(byId.get(id))));
  const connector=ln=>{const m=/[;,]\s*(and|or)\s*$/i.exec(lines[ln-1]);return m?{operator:m[1].toLowerCase(),line:ln,start:m.index,end:m.index+m[0].length}:null;};
  const omitted=[],groups=[];
  function visit(n){
    if(n.segments.length!==1)failure("multi_segment_or_empty_node",{node:n.id,lines:n.segments.map(s=>s.line)});
    const lead=n.segments[0].line;
    if(!n.children.length)return {type:"atom",line:lead,node:n.id};
    const children=n.children.map(id=>byId.get(id));
    if(children.some(c=>!kinds.has(c.kind))||new Set(children.map(c=>c.kind)).size!==1)failure("unsupported_child_kinds",{line:lead,kinds:children.map(c=>c.kind)});
    if(!/[:—–-]\s*$/.test(lines[lead-1]))failure("unconfirmed_list_leadin",{line:lead});
    const active=children.filter(c=>!isDeleted(c));
    for(const c of children.filter(isDeleted))omitted.push({line:c.segments[0].line,reason:"explicit_deleted_tombstone"});
    if(active.length<2)failure("insufficient_active_children",{line:lead});
    if(active.some(c=>c.segments[0]?.line<=lead))failure("non_monotone_child",{line:lead});
    const edges=active.slice(0,-1).map(c=>({after_line:terminal(c),cue:connector(terminal(c))}));
    // A final conjunction/disjunction is required at the penultimate active sibling boundary.
    // No connector is read from the last child's tail for this level: it may belong to an ancestor.
    const last=edges.at(-1)?.cue;
    if(!last)failure("missing_terminal_connector",{line:lead,edges});
    if(edges.some(e=>e.cue&&e.cue.operator!==last.operator))failure("mixed_sibling_connectors",{line:lead,edges});
    const out={type:"group",line:lead,node:n.id,operator:last.operator,connector_evidence:edges.filter(e=>e.cue).map(e=>e.cue),children:active.map(visit)};
    groups.push({line:lead,operator:out.operator,connector_lines:out.connector_evidence.map(x=>x.line)});
    return out;
  }
  try{
    const skeleton=visit(node);
    if(skeleton.type!=="group")return refuse("anchor_not_list");
    return {status:"review_required",anchor_line:anchorLine,skeleton,groups:groups.sort((a,b)=>a.line-b.line),omitted,scope:"Punctuation-based grouping candidate only; root lead-in, exceptions, external references and leaf semantics require review",ir_eligible:false};
  }catch(e){if(e?.reason)return refuse(e.reason,e.detail);throw e;}
}
function bindSkeleton(candidate,qualifiers){
  // Caller explicitly chooses which nested lead-ins are Boolean atoms and which are only frames.
  // No inferred root applicability. Formula represents only the list, under these assumptions.
  if(candidate.status!=="review_required"||candidate.skeleton?.type!=="group")throw Error("Unresolved list");
  const used=new Set();
  function rec(n,isRoot){
    if(n.type==="atom")return {op:"atom",id:"L"+n.line};
    let x={op:n.operator,args:n.children.map(c=>rec(c,false))};
    if(isRoot)return x;
    const k=String(n.line);if(!Object.hasOwn(qualifiers,k))throw Error("Unreviewed qualifier "+k);
    const mode=qualifiers[k];used.add(k);
    if(mode==="and")return {op:"and",args:[{op:"atom",id:"L"+n.line},x]};
    if(mode==="frame_only")return x;
    throw Error("Unsupported qualifier mode "+mode);
  }
  const formula=rec(candidate.skeleton,true);
  if(Object.keys(qualifiers).some(k=>!used.has(k)))throw Error("Unused qualifier");
  return {formula,qualifiers:{...qualifiers},review_required:true,ir_eligible:false};
}
function atoms(x){return x.op==="atom"?[x.id]:[...new Set(x.args.flatMap(atoms))];}
function evaluate(x,world){
  if(x.op==="atom"){if(typeof world[x.id]!=="boolean")throw Error("Unknown atom "+x.id);return world[x.id];}
  if(x.op==="and")return x.args.every(c=>evaluate(c,world));
  if(x.op==="or")return x.args.some(c=>evaluate(c,world));
  throw Error("Unknown operator");
}
function compile(x,index){
  if(x.op==="atom"){const i=index.get(x.id);if(i===undefined)throw Error("Missing atom");return bits=>((bits>>>i)&1)===1;}
  if(!["and","or"].includes(x.op)||!Array.isArray(x.args)||x.args.length<2)throw Error("Invalid formula");
  const f=x.args.map(c=>compile(c,index));return x.op==="and"?bits=>f.every(g=>g(bits)):bits=>f.some(g=>g(bits));
}
function compareFormulas(actual,expected){
  const ids=[...new Set([...atoms(actual),...atoms(expected)])].sort((a,b)=>Number(a.slice(1))-Number(b.slice(1)));
  if(ids.length>20)throw Error("Truth table cap exceeded");
  const index=new Map(ids.map((x,i)=>[x,i])),a=compile(actual,index),b=compile(expected,index),worlds=2**ids.length;
  let disagreements=0,witness=null;
  for(let mask=0;mask<worlds;mask++)if(a(mask)!==b(mask)){
    disagreements++;if(!witness)witness={assignment:Object.fromEntries(ids.map((id,i)=>[id,!!((mask>>>i)&1)])),actual:a(mask),expected:b(mask)};
  }
  return {atoms:ids,worlds,disagreements,first_witness:witness};
}
function operatorMutations(formula){
  const paths=[];
  function walk(n,path){if(n.op==="atom")return;paths.push(path);n.args.forEach((c,i)=>walk(c,[...path,i]));}walk(formula,[]);
  return paths.map(path=>{const x=JSON.parse(JSON.stringify(formula));let n=x;for(const i of path)n=n.args[i];const before=n.op;n.op=before==="and"?"or":"and";return {path,before,after:n.op,formula:x};});
}
function selfTest(){
  const a=(ok,name)=>{if(!ok)throw Error(name);return 1};let count=0;
  let t="# Section 1. Test\n1. (1) A person may act if—\n(a) one condition;\n(b) a further condition—\n(i) a test; and\n(ii) another test; or\n(c) another ground.";
  const p=reconstructList(t,2);
  count+=a(p.status==="review_required","nested candidate");
  count+=a(p.groups.map(g=>`${g.line}:${g.operator}`).join(",")==="2:or,4:and","nested connector attribution");
  count+=a(p.groups.find(g=>g.line===2).connector_lines.join(",")==="6","outer tail used once");
  let threw=false;try{bindSkeleton(p,{});}catch(e){threw=true;}count+=a(threw,"qualifier review mandatory");
  const f=bindSkeleton(p,{"4":"and"}).formula;
  const A=id=>({op:"atom",id}),G=(op,...args)=>({op,args});
  const expected=G("or",A("L3"),G("and",A("L4"),G("and",A("L5"),A("L6"))),A("L7"));
  count+=a(compareFormulas(f,expected).disagreements===0,"expected formula");
  count+=a(operatorMutations(f).every(m=>compareFormulas(m.formula,expected).disagreements>0),"operator mutations detectable");
  count+=a(reconstructList(t.replace("(a) one condition;","(a) one condition; and"),2).reason==="mixed_sibling_connectors","mixed sibling connectives defer");
  count+=a(reconstructList(t.replace("another test; or","another test;"),2).reason==="missing_terminal_connector","implicit connector defer");
  count+=a(reconstructList(t.replace("further condition—","further condition."),2).reason==="unconfirmed_list_leadin","no list lead-in");
  count+=a(reconstructList(t.replace("(b) a further condition—","(A) a further condition—"),2).reason==="structural_issues","orphan uppercase");
  count+=a(reconstructList(t+"\n(d) (Deleted by Act A1).",2).omitted.length===1,"explicit deleted slot");
  count+=a(reconstructList(t+"\n(d) uncertain.",2).reason==="missing_terminal_connector","not a tombstone");
  count+=a(reconstructList(t,3).reason==="anchor_not_list","leaf anchor");
  count+=a(reconstructList(t.replace("(i) a test; and","(i) a test; and\nContinuation."),2).status==="deferred","multiline ambiguity");
  count+=a(reconstructList(t.replace("(c) another ground.","(c) another ground.\nILLUSTRATIONS\n(a) Example."),2).status==="review_required","nonoperative sibling not in list");
  threw=false;try{evaluate(f,{});}catch(e){threw=true;}count+=a(threw,"unknown atom not false");
  count+=a(p.ir_eligible===false&&bindSkeleton(p,{"4":"and"}).ir_eligible===false,"promotion guard");
  threw=false;try{bindSkeleton(p,{"4":"and","99":"frame_only"});}catch(e){threw=true;}count+=a(threw,"unused assumption rejected");
  return count;
}
export {reconstructList,bindSkeleton,atoms,evaluate,compareFormulas,operatorMutations,selfTest};
