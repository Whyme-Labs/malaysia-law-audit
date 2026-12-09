// Deterministic rule-cue triage; never emits validated legislative IR.
// Cue offsets use zero-based UTF-16 code units in the original line, end exclusive.
function classifyLine(line) {
  // Priority is deliberate: legal consequences and modifiers are not new actor duties.
  const patterns = [
    ["sanction", /\b(?:commits?|commit)\s+an offence\b|\bshall(?:\s*,[^,;]+,)?\s+be (?:liable|guilty)\b/i],
    ["exemption", /\bshall\s+be\s+exempted\b|\bis\s+not\s+applicable\b|\bneed\s+not\s+comply\b/i],
    ["legal_effect", /\bshall\s+(?:not\s+)?(?:cease|become)\b|\bshall(?:\s*,[^,;]+,)?\s+be\s+(?:deemed|treated|construed)\b|\b(?:is|are)\s+(?:a\s+contract\s+)?(?:not\s+)?voidable\b|\bdoes\s+not\s+render\b[^.;]*\bvoidable\b/i],
    ["definition", /["“][^"”]+["”][^.;]{0,100}\bmeans\b/i],
    ["right", /\b(?:is|are)\s+entitled\s+to\b/i],
    ["permission", /\bshall\s+(?:have\s+the\s+power|be\s+allowed)\s+to\b/i],
    ["embedded", /^\s*\([a-z]+\)\s+such\b[^.;]*\bas\b[^.;]*\bmay\b/i],
    ["condition", /\b(?:is|are)\s+subject\s+to\b/i]
  ];
  const modal = /\b(?:shall|must|may|need not)\b/gi;
  const flags=[];
  if (/\b(?:where|whenever|if|unless|provided that|subject to|notwithstanding|when|upon|in the case|exception|except)\b/i.test(line)) flags.push("condition_or_exception");
  if (/\b(?:subsection|section|article|paragraph|clause|schedule)s?\s*[\d(]/i.test(line)) flags.push("cross_reference");
  if (/[—:]\s*$/.test(line)) flags.push("list_continuation");
  if ((line.match(modal)||[]).length>1) flags.push("multiple_modals");
  if (/\b(?:shall|must)\s+be\b/i.test(line)) flags.push("passive_or_legal_effect");
  if (/\b(?:within|not later than|not exceeding|as soon as practicable|without unnecessary delay)\b/i.test(line)) flags.push("time_or_numeric_bound");
  if (/\b(?:may\s+be\s+(?:prescribed|determined|required|specified)|may\s+extend\s+to)\b/i.test(line)) flags.push("subordinate_modifier");
  const result=(label,m)=>({label, cue:m?{start:m.index,end:m.index+m[0].length}:null,flags});
  for(const [label,p] of patterns){const m=p.exec(line);if(m)return result(label,m);}
  const m=/\b(?:shall|must|may)\b/i.exec(line);
  if (!m) return result("none",null);
  const after=line.slice(m.index);
  if (/^may\s+(?:be\s+(?:prescribed|determined|required|specified)|extend\s+to)\b/i.test(after)) return result("embedded",m);
  if (/^(?:shall|must)\s+not\b/i.test(after)||(/\bno\s+(?:person|employer|company|individual|member)\b/i.test(line.slice(0,m.index))&&/^(?:shall|must|may)\b/i.test(after))) return result("prohibition",m);
  return result(m[0].toLowerCase()==="may"?"permission":"duty",m);
}
function scan(text) {
  const rows=[]; let illustrations=false;
  for(const [i,line] of text.split(/\r?\n/).entries()){
    if(!line.trim()||/^\s*#/.test(line))continue;
    if(/^\s*ILLUSTRATIONS?\s*$/i.test(line)){illustrations=true;continue}
    const r=illustrations?{label:"illustration",cue:null,flags:["illustrative_context"]}:classifyLine(line);
    rows.push({line:i+1,...r,review_required:r.label!=="none"&&r.label!=="illustration",ir_eligible:false});
  }
  return rows;
}
function baseline(line) {
  const m=/\b(shall|must|may)\b/i.exec(line);
  if(!m)return "none";
  if(/^(?:shall|must)\s+not\b/i.test(line.slice(m.index)))return "prohibition";
  return m[0].toLowerCase()==="may"?"permission":"duty";
}
function evaluate(cases) {
  const groups={};
  const add=(key,g,p,b)=>{const s=groups[key]??={lines:0,positive:0,tp:0,fp:0,fn:0,exact:0,baseline_exact:0,baseline_tp:0,baseline_fp:0,baseline_fn:0,confusion:{}};
    const pos=x=>x!=="none"&&x!=="illustration";
    s.lines++;s.positive+=+pos(g);s.tp+=+(pos(g)&&pos(p));s.fp+=+(!pos(g)&&pos(p));s.fn+=+(pos(g)&&!pos(p));s.exact+=+(g===p);s.baseline_exact+=+(g===b);s.baseline_tp+=+(pos(g)&&pos(b));s.baseline_fp+=+(!pos(g)&&pos(b));s.baseline_fn+=+(pos(g)&&!pos(b));const k=g+" -> "+p;s.confusion[k]=(s.confusion[k]||0)+1;
  };
  const errors=[];
  for(const c of cases){const rows=scan(c.text);const lines=c.text.split(/\r?\n/);const available=new Set(rows.map(r=>r.line));
    for(const id of Object.keys(c.labels))if(!available.has(Number(id)))throw Error("Annotation outside body: "+c.path+":"+id);
    for(const r of rows){const g=c.labels[r.line]||"none";const b=baseline(lines[r.line-1]);add("all",g,r.label,b);add(c.split,g,r.label,b);if(g!==r.label)errors.push({path:c.path,line:r.line,expected:g,predicted:r.label,flags:r.flags});}
  }
  for(const s of Object.values(groups)){s.precision=s.tp/(s.tp+s.fp||1);s.recall=s.tp/(s.tp+s.fn||1);s.accuracy=s.exact/s.lines;s.baseline_accuracy=s.baseline_exact/s.lines;s.baseline_precision=s.baseline_tp/(s.baseline_tp+s.baseline_fp||1);s.baseline_recall=s.baseline_tp/(s.baseline_tp+s.baseline_fn||1);}
  return {groups,errors};
}
export {classifyLine, scan, baseline, evaluate};
