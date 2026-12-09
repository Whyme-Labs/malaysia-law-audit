// Narrow source-grounded binding candidates; never a legal or IR approval.
// Source spans are zero-based UTF-16 offsets, end exclusive.
function extractBinding(line,anchor){
  // Reviewed operative anchors only. This function does not verify the supplied
  // source hash; the offline validator checks actual bytes before replay.
  const deferred=(reason,detail=[])=>({status:"deferred",reason,detail,review_required:true,ir_eligible:false});
  if(typeof line!=="string"||!anchor||anchor.context!=="reviewed_operative_anchor"||!Number.isInteger(anchor.line)||anchor.line<1||
    typeof anchor.path!=="string"||anchor.path.startsWith("/")||anchor.path.split(/[\\/]/).includes("..")||!anchor.blob?.match(/^[0-9a-f]{40}$/))return deferred("unverified_source_context");
  const prefix=/^\s*(?:\d+[a-z]*\.\s*)?(?:\(\d+[a-z]*\)\s*)?/i.exec(line)[0].length;
  let body=line.slice(prefix);
  const boundary=anchor.boundary||"plain";
  if(!["plain","amendment_quote_end"].includes(boundary))return deferred("unsupported_container_boundary");
  if(boundary==="amendment_quote_end"){
    if(!body.endsWith("”."))return deferred("unconfirmed_container_closure");
    body=body.slice(0,-2);
  }
  if(!body.trim()||/^\s*#/.test(body))return deferred("not_an_operative_sentence");
  // Each grammar consumes the complete anchored line. Named capture indices
  // preserve exactly where each semantic candidate came from.
  const patterns=[
    ["breach_commissioner",/^(?:Where )(?<trigger>(?<intro>a data controller) has reason to believe that (?<breach>a personal data breach) has occurred), (?<actor>the data controller) (?<modal>shall)(?<timing>, as soon as practicable,)?\s+(?<action>notify) (?<recipient>the Commissioner)(?<form> in the manner and form as determined by the Commissioner)?\.$/di],
    ["breach_subject",/^Where (?<trigger>(?<breach>the personal data breach) (?<reference>under subsection \(\d+[a-z]*\)) causes or likely to cause (?<harm>any significant harm) to (?<subject>the data subject)), (?<actor>the data controller) (?<modal>shall) (?<action>notify) (?<object>the personal data breach) to (?<recipient>the data subject)(?<form> in the manner and form as determined by the Commissioner)?(?<timing> without unnecessary delay)?\.$/di],
    ["portability_request",/^(?<reference>Subject to subsection \(\d+[a-z]*\)), (?<actor>a data subject) (?<modal>may) (?<action>request) (?<controller>the data controller) to (?<transfer>transmit) (?<data>his personal data) to (?<destination>another data controller) of his choice directly by giving (?<notice>a notice in writing by way of electronic means) to (?<recipient>the data controller)\.$/di],
    ["portability_conditions",/^(?<request>The request for data portability) referred to in (?<reference>subsection \(\d+[a-z]*\)) is subject to (?<feasible>technical feasibility) (?<connector>and) (?<compatible>compatibility of the data format)\.$/di],
    ["portability_transmit",/^Upon (?<receipt>receiving (?<request>the request for data portability) (?<reference>under subsection \(\d+[a-z]*\))), (?<actor>the data controller) (?<modal>shall) (?<action>complete the transmission of) (?<data>personal data) (?<timing>within the period as may be prescribed)\.$/di],
    ["plant_operation",/^(?<actor>No person) (?<modal>shall) (?<action>operate)(?<coord> or cause or permit to be operated| or cause to be operated| or permit to be operated)? (?<plant>any plant) (?<installed>that has been installed under (?<reference>section \d+[a-z]*)) (?<unless>unless) (?<certificate>the plant has a certificate of fitness) (?<issuer>issued by an officer or a licensed person)\.$/di],
    ["plant_installation",/^(?<actor>No person) (?<modal>shall) (?<action>install)(?<coord> or cause to be installed)? (?<plant>any prescribed plant) (?<reference>under section \d+[a-z]*) (?<unless>unless) (?<requirements>the person ensures that the plant has fulfilled all the requirements prescribed by the Minister) (?<connector>and) (?<approval>has obtained the written approval from the Director General)\.$/di]
  ];
  const matches=patterns.flatMap(([family,re])=>{const m=re.exec(body);return m?[{family,m}]:[]});
  if(matches.length!==1)return deferred(matches.length?"ambiguous_grammar":"unsupported_grammar");
  const {family,m}=matches[0];
  const spans=Object.fromEntries(Object.entries(m.indices.groups).filter(([,x])=>x).map(([key,[a,b]])=>[key,{start:prefix+a,end:prefix+b}]));
  if(boundary==="amendment_quote_end")spans.container_closure={start:line.length-2,end:line.length};
  const varOf=(id,sort,mentions=[],origin="text")=>({id,sort,mentions,origin});
  const atom=(pred,args,evidence)=>({op:"atom",pred,args,evidence});
  const all=(...args)=>({op:"and",args});
  const literal=value=>({op:"literal",value});
  const ref=key=>({kind:"cross_provision_dependency",span:key,resolution:"pending"});
  const event=(id,args,evidence)=>({id,args,evidence});
  let vars=[],events=[],condition=literal(true),exception=literal(false),dependencies=[],mode=null,kind="rule_candidate",unresolved=["applicability_and_commencement","independent_semantic_review"];
  switch(family){
    case "breach_commissioner":
      vars=[varOf("c","controller",["intro","actor"]),varOf("b","breach",["breach"])];
      mode="must";events=[event("notify_commissioner",["c","b"],["actor","action","recipient","breach"])];
      condition=atom("reason_believe",["c","b"],["trigger"]);
      unresolved.push("notice_form_and_timing");
      break;
    case "breach_subject":
      vars=[varOf("c","controller",["actor"]),varOf("b","breach",["breach","object"]),varOf("s","subject",["subject","recipient"])];
      mode="must";events=[event("notify_subject",["c","b","s"],["actor","action","object","recipient"])];
      condition=atom("significant_harm",["b","s"],["trigger","harm","subject"]);
      dependencies=[ref("reference")];unresolved.push("cross_reference_trigger_semantics","notice_form_and_timing");
      break;
    case "portability_request":
      vars=[varOf("s","subject",["actor","data"]),varOf("c","controller",["controller","recipient"]),varOf("d","controller",["destination"]),varOf("r","request",["action","notice"],"introduced_event_identity")];
      mode="may";events=[event("request_portability",["s","c","d","r"],["actor","action","controller","destination","notice"])];
      condition=all(atom("direct_request",["r","s","c","d"],["actor","action","transfer","data","controller","destination"]),{op:"not",arg:{op:"eq",args:["c","d"],evidence:["destination"]}},atom("written_electronic",["r"],["notice"]));
      dependencies=[ref("reference")];unresolved.push("cross_reference_conditions","representative_route_not_modeled");
      break;
    case "portability_conditions":
      kind="condition_candidate";vars=[varOf("r","request",["request"])];
      condition=all(atom("feasible",["r"],["feasible"]),atom("compatible",["r"],["compatible"]));
      dependencies=[ref("reference")];unresolved.push("condition_attachment");
      break;
    case "portability_transmit":
      vars=[varOf("c","controller",["actor"]),varOf("r","request",["request"]),varOf("s","subject",[],"unresolved_reference"),varOf("d","controller",[],"unresolved_reference")];
      mode="must";events=[event("transmit_portability",["c","d","s","r"],["actor","action","data","request"])];
      condition=atom("received",["c","r"],["receipt","actor"]);
      dependencies=[ref("reference")];unresolved.push("request_subject_and_destination_binding","cross_reference_conditions","prescribed_period");
      break;
    case "plant_operation":
      vars=[varOf("o","person",["actor"]),varOf("p","plant",["plant","installed","certificate"])];
      mode="must_not";events=[event("operate_plant",["o","p"],["actor","action","plant"])];
      if(m.groups.coord?.toLowerCase().includes("cause"))events.push(event("cause_plant_operation",["o","p"],["actor","coord","plant"]));
      if(m.groups.coord?.toLowerCase().includes("permit"))events.push(event("permit_plant_operation",["o","p"],["actor","coord","plant"]));
      condition=atom("installed_under_section",["p"],["installed","reference"]);
      exception={op:"exists",var:varOf("q","certificate",["certificate"]),body:all(atom("certificate_for",["q","p"],["certificate","plant"]),atom("eligible_issuer",["q"],["issuer"]))};
      dependencies=[ref("reference")];unresolved.push("certificate_validity_and_termination","eligible_issuer_definition");
      break;
    case "plant_installation":
      vars=[varOf("o","person",["actor","requirements"]),varOf("p","plant",["plant","requirements"])];
      mode="must_not";events=[event("install_plant",["o","p"],["actor","action","plant"])];
      if(m.groups.coord)events.push(event("cause_plant_installation",["o","p"],["actor","coord","plant"]));
      condition=atom("prescribed_under_section",["p"],["plant","reference"]);
      exception=all(atom("ensures_plant_requirements",["o","p"],["requirements"]),atom("obtains_written_approval",["o","p"],["approval"]));
      dependencies=[ref("reference")];unresolved.push("prescribed_requirements_and_approval_semantics","quantification_of_all_requirements");
      break;
    default:throw Error("Unimplemented grammar");
  }
  return {status:"candidate",family,kind,source:{path:anchor.path,blob:anchor.blob,line:anchor.line,context:anchor.context,boundary},spans,vars,mode,events,condition,exception,dependencies,unresolved,review_required:true,ir_eligible:false};
}
function validateCandidate(c,line){
  if(c.status!=="candidate")return c.ir_eligible===false&&c.review_required===true;
  const fail=s=>{throw Error(s)};
  const ids=new Set(Object.keys(c.spans));const used=new Set();
  const evidence=(xs,allowEmpty=false)=>{
    if(!Array.isArray(xs)||(!allowEmpty&&!xs.length)||xs.some(k=>!ids.has(k)))fail("Missing evidence");
    xs.forEach(x=>used.add(x));
  };
  for(const s of Object.values(c.spans))if(!Number.isInteger(s.start)||!Number.isInteger(s.end)||s.start<0||s.end<=s.start||s.end>line.length)fail("Invalid source span");
  const sorts=new Set(["controller","breach","subject","request","person","plant","certificate"]);
  const predicates={reason_believe:["controller","breach"],significant_harm:["breach","subject"],direct_request:["request","subject","controller","controller"],written_electronic:["request"],feasible:["request"],compatible:["request"],received:["controller","request"],installed_under_section:["plant"],certificate_for:["certificate","plant"],eligible_issuer:["certificate"],prescribed_under_section:["plant"],ensures_plant_requirements:["person","plant"],obtains_written_approval:["person","plant"]};
  const events={notify_commissioner:["controller","breach"],notify_subject:["controller","breach","subject"],request_portability:["subject","controller","controller","request"],transmit_portability:["controller","controller","subject","request"],operate_plant:["person","plant"],cause_plant_operation:["person","plant"],permit_plant_operation:["person","plant"],install_plant:["person","plant"],cause_plant_installation:["person","plant"]};
  const add=(env,v)=>{
    if(env.has(v.id)||!sorts.has(v.sort)||!["text","introduced_event_identity","unresolved_reference"].includes(v.origin))fail("Invalid variable");
    evidence(v.mentions,v.origin==="unresolved_reference");return new Map([...env,[v.id,v.sort]]);
  };
  let env=new Map();for(const v of c.vars)env=add(env,v);
  const terms=(xs,e,expected)=>{
    if(!expected||!Array.isArray(xs)||xs.length!==expected.length||xs.some((x,i)=>e.get(x)!==expected[i]))fail("Unbound or ill-typed term");
  };
  function check(x,e){
    if(x.op==="literal"){if(typeof x.value!=="boolean")fail("Invalid literal");return;}
    if(x.op==="atom"){terms(x.args,e,Object.hasOwn(predicates,x.pred)?predicates[x.pred]:null);evidence(x.evidence);return;}
    if(x.op==="eq"){if(x.args.length!==2||!e.has(x.args[0])||e.get(x.args[0])!==e.get(x.args[1]))fail("Ill-typed equality");evidence(x.evidence);return;}
    if(x.op==="not"){check(x.arg,e);return;}
    if(x.op==="and"||x.op==="or"){if(x.args.length<2)fail("Invalid connective");x.args.forEach(y=>check(y,e));return;}
    if(x.op==="exists"||x.op==="forall"){check(x.body,add(e,x.var));return;}
    fail("Invalid expression");
  }
  check(c.condition,env);check(c.exception,env);
  for(const v of c.events){terms(v.args,env,Object.hasOwn(events,v.id)?events[v.id]:null);evidence(v.evidence);}
  if(c.kind==="rule_candidate"&&(!c.events.length||!["must","must_not","may"].includes(c.mode)))fail("Invalid rule frame");
  if(c.kind==="condition_candidate"&&(c.events.length||c.mode!==null))fail("Invalid condition frame");
  for(const d of c.dependencies)evidence([d.span]);
  // Timing, form and connective spans remain preserved even where not semantically bound.
  if(c.ir_eligible!==false||c.review_required!==true||!c.unresolved.length)fail("Premature promotion");
  return true;
}
function signature(c){
  if(c.status!=="candidate")return {status:c.status,reason:c.reason};
  const strip=x=>{
    if(x.op==="atom")return {op:x.op,pred:x.pred,args:x.args};
    if(x.op==="eq")return {op:x.op,args:x.args};
    if(x.op==="literal")return x;
    if(x.op==="not")return {op:x.op,arg:strip(x.arg)};
    if(x.op==="exists"||x.op==="forall")return {op:x.op,var:{id:x.var.id,sort:x.var.sort},body:strip(x.body)};
    return {op:x.op,args:x.args.map(strip)};
  };
  return {status:c.status,family:c.family,kind:c.kind,mode:c.mode,vars:c.vars.map(({id,sort,origin})=>({id,sort,origin})),events:c.events.map(({id,args})=>({id,args})),condition:strip(c.condition),exception:strip(c.exception),dependencies:c.dependencies.length};
}
function selfTest(){
  const a={context:"reviewed_operative_anchor",path:"synthetic.md",blob:"0".repeat(40),line:1};
  const checks=[],check=(x,n)=>{if(!x)throw Error(n);checks.push(n)};
  const op="No person shall operate any plant that has been installed under section 12 unless the plant has a certificate of fitness issued by an officer or a licensed person.";
  const both=op.replace("operate any","operate or cause or permit to be operated any");
  const r=extractBinding(both,a);
  check(r.status==="candidate"&&r.events.length===3,"coordinated operation frames");
  check(r.events.map(e=>e.id).join(",")==="operate_plant,cause_plant_operation,permit_plant_operation","preserve coordination");
  check(r.mode==="must_not","negative universal actor modality");
  check(r.exception.op==="exists"&&r.exception.body.args.every(x=>x.args[0]==="q"),"one certificate witness");
  check(r.exception.body.args[0].args[1]==="p","same plant object");
  check(validateCandidate(r,both),"evidence and variable validation");
  check(both.slice(r.spans.reference.start,r.spans.reference.end)==="section 12","reference span");
  check(extractBinding(op,a).events.length===1,"direct action only");
  check(extractBinding(op.replace("unless","if"),a).status==="deferred","changed exception polarity deferred");
  check(extractBinding(op.replace("officer or","officer and"),a).status==="deferred","changed issuer connector deferred");
  check(extractBinding(op.replace("the plant has","another plant has"),a).status==="deferred","different object deferred");
  check(extractBinding(op.replace("No person","A person"),a).status==="deferred","negation mutation deferred");
  check(extractBinding(op+" Additional requirement.",a).status==="deferred","unconsumed suffix deferred");
  check(extractBinding(op,{...a,context:"illustration"}).reason==="unverified_source_context","context guard");
  check(extractBinding(op,{...a,blob:"missing"}).reason==="unverified_source_context","source pin guard");
  const n="Where a data controller has reason to believe that a personal data breach has occurred, the data controller shall notify the Commissioner.";
  const nc=extractBinding(n,a);
  check(nc.status==="candidate"&&nc.events[0].id==="notify_commissioner","notification frame");
  check(nc.condition.args.join(",")==="c,b"&&nc.events[0].args.join(",")==="c,b","same breach identity");
  check(extractBinding(n.replace("the data controller shall","another data controller shall"),a).status==="deferred","different actor deferred");
  check(extractBinding(n.replace("shall","may"),a).status==="deferred","unsupported modality deferred");
  const req="Upon receiving the request for data portability under subsection (7), the data controller shall complete the transmission of personal data within the period as may be prescribed.";
  const rc=extractBinding(req,a);
  check(rc.status==="candidate"&&rc.dependencies.length===1&&rc.vars.filter(v=>v.origin==="unresolved_reference").length===2,"unresolved request destination retained");
  check(rc.condition.args.join(",")==="c,r","receipt preserves request identity");
  check(validateCandidate(rc,req),"unresolved typed candidate validation");
  check(r.ir_eligible===false&&nc.ir_eligible===false&&rc.ir_eligible===false,"no automatic rule promotion");
  const bad=JSON.parse(JSON.stringify(r));bad.exception.body.args[0].args[0]="other";
  let rejected=false;try{validateCandidate(bad,both)}catch(e){rejected=true}check(rejected,"unbound certificate rejected");
  check(extractBinding(both.toUpperCase(),a).events.length===3,"case invariant coordination");
  const closed=extractBinding(req+"”.",{...a,boundary:"amendment_quote_end"});
  check(closed.status==="candidate"&&validateCandidate(closed,req+"”.")&&closed.spans.container_closure.start===req.length,"explicit amendment closing quotation");
  check(extractBinding(req+"”.",a).status==="deferred","unconfirmed closing quotation deferred");
  check(extractBinding(req,{...a,boundary:"amendment_quote_end"}).reason==="unconfirmed_container_closure","closure must match source");
  const illTyped=JSON.parse(JSON.stringify(r));illTyped.events[0].args.reverse();
  rejected=false;try{validateCandidate(illTyped,both)}catch(e){rejected=true}check(rejected,"event argument sort mismatch");
  return checks;
}
export {extractBinding,validateCandidate,signature,selfTest};
