// Review-only quantitative cues; not complete obligations, deadlines or legal rules.
const ones=["zero","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen","eighteen","nineteen"];
const tens=["","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety"];
const words=new Map();
function english(n){
  if(n<20)return ones[n];
  if(n<100)return tens[Math.floor(n/10)]+(n%10?"-"+ones[n%10]:"");
  if(n<1000)return ones[Math.floor(n/100)]+" hundred"+(n%100?" "+english(n%100):"");
  return ones[Math.floor(n/1000)]+" thousand"+(n%1000?" "+english(n%1000):"");
}
for(let n=0;n<=9999;n++)words.set(english(n).replace(/-/g," "),n);
function parseNumber(raw){
  if(/^(?:0|[1-9]\d{0,3}|[1-9],\d{3})$/.test(raw))return +raw.replace(/,/g,"");
  const normalized=raw.toLowerCase().replace(/-/g," ").replace(/\s+/g," ").replace(/\b(hundred|thousand) and /g,"$1 ");
  return words.has(normalized)?words.get(normalized):null;
}
const atom=[...ones,...tens.filter(Boolean),"hundred","thousand","million","billion"].join("|");
const NUM="(?:\\d[\\d,]*|(?:"+atom+")(?:[ -](?:"+atom+"|and))*)";
const UNIT="(?:(?:working|business|clear|calendar)\\s+)?(?:days?|months?|years?|hours?)";
const prefix=/^\s*(?:\d+[a-z]*\.\s*)?(?:\(\d+[a-z]*\)\s*)?/i;
function extractQuantities(line,anchor){
  const defer=(reason)=>({status:"deferred",reason,review_required:true,ir_eligible:false});
  if(typeof line!=="string"||!anchor||anchor.context!=="reviewed_operative_anchor"||!Number.isInteger(anchor.line)||anchor.line<1||typeof anchor.path!=="string"||anchor.path.startsWith("/")||anchor.path.split(/[\\/]/).includes("..")||!anchor.blob?.match(/^[0-9a-f]{40}$/))return defer("unverified_source_context");
  const boundary=anchor.boundary||"plain";
  if(boundary!=="plain"&&boundary!=="amendment_quote_end")return defer("unsupported_container_boundary");
  const offset=prefix.exec(line)[0].length;
  let body=line.slice(offset);
  if(boundary==="amendment_quote_end"){if(!body.endsWith("”."))return defer("unconfirmed_container_closure");body=body.slice(0,-2);}
  if(!body.trim()||/^\s*#/.test(body))return defer("not_an_operative_line");
  const patterns=[
    ["deadline",new RegExp("\\b(?<cue>not later than|no later than|within)\\s+(?<number>"+NUM+")\\s+(?<unit>"+UNIT+")\\b(?:\\s+(?<anchor>from|of|after|before)\\b)?","gdi")],
    ["employee_threshold",new RegExp("\\b(?<cue>not less than|no fewer than|at least|more than|not more than|no more than|at most|less than|fewer than)\\s+(?<number>"+NUM+")\\s+(?<unit>employees?)\\b","gdi")],
    ["employee_threshold",new RegExp("\\b(?<number>"+NUM+")\\s+(?<cue>or more|or fewer|or less)\\s+(?<unit>employees?)\\b","gdi")]
  ];
  const candidates=[],blocked=[];
  const span=([start,end])=>({start:offset+start,end:offset+end});
  for(const [kind,pattern] of patterns)for(const m of body.matchAll(pattern)){
    const before=body.slice(0,m.index),after=body.slice(m.index+m[0].length);
    // Avoid suffix extraction from negated or larger/compound numeric expressions.
    if(/\b(?:not|never|without)\s*$/i.test(before)||new RegExp("(?:\\b(?:"+atom+"|and)|\\d|[-,])\\s*$","i").test(before)&&kind==="employee_threshold"&&m.indices.groups.number[0]===m.index){
      blocked.push("unsupported_prefix");continue;
    }
    const value=parseNumber(m.groups.number);
    if(value===null){blocked.push("unsupported_number");continue;}
    if(kind==="deadline"&&!m.groups.anchor&&new RegExp("^\\s*(?:and|or|to)\\s+"+NUM+"\\s+"+UNIT+"\\b","i").test(after)){
      blocked.push("compound_duration");continue;
    }
    const cue=m.groups.cue.toLowerCase(),unit=m.groups.unit.toLowerCase().replace(/\s+/g," ");
    const op=kind==="deadline"?"upper_bound_surface":({
      "not less than":"gte","no fewer than":"gte","at least":"gte","or more":"gte","more than":"gt","not more than":"lte","no more than":"lte","at most":"lte","or fewer":"lte","or less":"lte","less than":"lt","fewer than":"lt"
    })[cue];
    const anchorCue=m.groups.anchor?.toLowerCase()||null;
    const list=kind==="deadline"&&/(?:\u2014|:)\s*$/.test(body);
    const spans=Object.fromEntries(Object.entries(m.indices.groups).filter(([,x])=>x).map(([k,x])=>[k,span(x)]));
    candidates.push({kind,operator:op,amount:value,unit,
      cue,anchor_cue:anchorCue,attachment:list?"pending_list":"pending_rule_binding",span:span(m.indices[0]),spans,
      unresolved:kind==="deadline"?["actor_and_trigger_binding","time_counting_and_calendar","exceptions_and_extensions","scope_and_commencement"]:["employer_and_workplace_binding","counting_and_scope","exceptions_and_deeming","scope_and_commencement"]});
  }
  // Normalize plural units without converting units or stripping qualifiers.
  for(const c of candidates){const raw=line.slice(c.spans.unit.start,c.spans.unit.end).toLowerCase().replace(/\s+/g," ");c.unit=raw.replace(/(employee|day|month|year|hour)s$/,"$1");}
  // A blocked construction may overlap a shorter lexical match; do not cherry-pick.
  if(blocked.length)return defer([...new Set(blocked)].sort().join("+"));
  candidates.sort((a,b)=>a.span.start-b.span.start||a.span.end-b.span.end);
  for(let i=1;i<candidates.length;i++)if(candidates[i-1].span.end>candidates[i].span.start)return defer("overlapping_quantities");
  if(!candidates.length)return defer("no_supported_quantity");
  return {status:"candidate",source:{path:anchor.path,blob:anchor.blob,line:anchor.line,context:anchor.context,boundary},candidates,review_required:true,ir_eligible:false};
}
function signature(r){
  return r.status==="candidate"?{status:r.status,candidates:r.candidates.map(({kind,operator,amount,unit,cue,anchor_cue,attachment})=>({kind,operator,amount,unit,cue,anchor_cue,attachment}))}:{status:r.status,reason:r.reason};
}
function verifySpans(r,line){
  if(r.review_required!==true||r.ir_eligible!==false)throw Error("Premature promotion");
  if(r.status!=="candidate")return true;
  for(const c of r.candidates){
    const valid=s=>Number.isInteger(s.start)&&Number.isInteger(s.end)&&s.start>=0&&s.end>s.start&&s.end<=line.length;
    if(!valid(c.span)||!Object.values(c.spans).every(s=>valid(s)&&s.start>=c.span.start&&s.end<=c.span.end))throw Error("Invalid evidence range");
    const t=k=>line.slice(c.spans[k].start,c.spans[k].end);
    if(parseNumber(t("number"))!==c.amount||t("cue").toLowerCase()!==c.cue||!c.unresolved.length)throw Error("Evidence mismatch");
    if(t("unit").toLowerCase().replace(/\s+/g," ").replace(/(employee|day|month|year|hour)s$/,"$1")!==c.unit)throw Error("Unit mismatch");
    if((c.spans.anchor?t("anchor").toLowerCase():null)!==c.anchor_cue)throw Error("Anchor mismatch");
  }
  return true;
}
function selfTest(){
  const a={path:"synthetic.md",blob:"0".repeat(40),line:1,context:"reviewed_operative_anchor"},tests=[];
  function check(ok,n){if(!ok)throw Error(n);tests.push(n);}
  const run=s=>{const x=extractQuantities(s,a);verifySpans(x,s);return x;};
  const first=s=>run(s).candidates[0];
  check(first("within twenty-one days from receipt.").amount===21,"hyphenated number");
  check(first("within one hundred and five working days after receipt.").amount===105,"hundreds with conjunction");
  check(first("within 1,234 days.").amount===1234,"comma digit number");
  check(first("within 14 business days.").unit==="business day","business-day qualifier");
  check(first("within thirty months after approval.").unit==="month","no month/day conversion");
  check(first("within fourteen days from the date—").attachment==="pending_list","pending list attachment");
  check(first("not later than 21 days before expiry.").anchor_cue==="before","before versus after");
  check(first("five or more employees").operator==="gte","inclusive count");
  check(first("more than five employees").operator==="gt","exclusive count");
  check(first("not more than five employees").operator==="lte","upper count");
  check(first("fewer than five employees").operator==="lt","exclusive upper count");
  check(first("one hundred and five or more employees").amount===105,"no number suffix truncation");
  check(run("within one month and five days.").status==="deferred","compound duration deferred");
  check(run("not within five days.").status==="deferred","negated deadline deferred");
  check(run("within one million days.").status==="deferred","unsupported number deferred");
  check(run("within 14 to 21 days.").status==="deferred","range not truncated");
  check(run("fine not exceeding five hundred ringgit per day.").status==="deferred","monetary fine not deadline");
  check(run("imprisonment for a term not exceeding one year.").status==="deferred","sentence length not deadline");
  check(run("within fourteen days and within thirty days.").candidates.length===2,"multiple explicit bounds");
  check(extractQuantities("within five days.",{...a,context:"illustration"}).reason==="unverified_source_context","context guard");
  check(extractQuantities("within five days.",{...a,boundary:"amendment_quote_end"}).status==="deferred","boundary guard");
  check(run("within fourteen days.").ir_eligible===false,"review-only output");
  return tests;
}
export {extractQuantities,signature,verifySpans,selfTest};
