// Review-only proposition candidates. Never grants legal authority or emits verified IR.
// Physical line offsets are UTF-16, end exclusive.
import {classifyLine} from './rule_cues.mjs';
import {parseProvisionCase as parseProvision} from './clause_tree_case.mjs';
function splitSpans(line) {
  // UTF-16 offsets, no source text emitted. Only split at strong boundaries.
  const spans=[], reasons=[];
  let start=0, parens=0, square=0, curly=0, quotes=0, straight=false;
  const push=(end,next,reason)=>{
    let a=start,b=end;while(a<b&&/\s/.test(line[a]))a++;while(b>a&&/\s/.test(line[b-1]))b--;
    if(a<b)spans.push({start:a,end:b,boundary_after:reason});
    start=next;
  };
  const prefixes=/^\s*\*?\d+[a-z]*\.\s*(?:\([a-z0-9]+\)\s*)*/i;
  const prefixEnd=prefixes.exec(line)?.[0].length||0;
  const abbreviations=/\b(?:s|ss|art|arts|cl|cls|no|nos|para|paras|p|pp|mr|mrs|ms|dr|prof|etc|e\.g|i\.e|w\.e\.f|a\.m|p\.m|u\.k|u\.s|f\.m|l\.n|a\.r)\.$/i;
  for(let i=0;i<line.length;i++){
    const ch=line[i];
    if(ch==="“")quotes++;
    else if(ch==="”"){if(quotes)quotes--;else reasons.push("unmatched_curly_quote");}
    else if(ch==='"')straight=!straight;
    if(quotes||straight)continue;
    if(ch==="(")parens++;else if(ch===")"){if(parens)parens--;else reasons.push("unmatched_parenthesis");}
    if(ch==="[")square++;else if(ch==="]"){if(square)square--;else reasons.push("unmatched_square");}
    if(ch==="{")curly++;else if(ch==="}"){if(curly)curly--;else reasons.push("unmatched_brace");}
    if(parens||square||curly||i<prefixEnd)continue;
    const next=line.slice(i+1);
    if(ch==="."&&/^\s+[A-Z“"]/.test(next)){
      const before=line.slice(start,i+1);
      if(abbreviations.test(before)||/\b[A-Z]\.$/.test(before)||/(?:\b[A-Za-z]\.){2,}$/.test(before))continue;
      push(i+1,i+1,"sentence");
    }else if((ch===":"||ch===";")&&/^\s*provided(?:\s+further)?\s+that\b/i.test(next)){
      push(i+1,i+1,"proviso");
    }
  }
  if(parens||square||curly||quotes||straight)reasons.push("unclosed_delimiter");
  // Unbalanced line may be a multi-line quotation. Do not invent boundaries.
  if(reasons.length){spans.length=0;start=0;}
  push(line.length,line.length,"end_of_line");
  return {spans,issues:[...new Set(reasons)]};
}
function effectKind(label,segment) {
  if(label==="legal_effect"){
    if(/\b(?:commencement|come into operation)\b/i.test(segment))return "commencement";
    if(/\bshall\s+apply\b/i.test(segment))return "applicability";
    if(/\b(?:void|voidable|invalidate|rescinds?)\b/i.test(segment))return "legal_status";
    if(/\b(?:deemed|treated|construed)\b/i.test(segment))return "deeming";
    return "constitutive_other";
  }
  return ({duty:"obligation",prohibition:"prohibition",permission:"permission",right:"right",exemption:"exemption",definition:"definition",sanction:"sanction",condition:"condition",embedded:"modifier",mixed:"compound_unresolved",illustration:"illustration",none:"unclassified"})[label]||"unclassified";
}
function classifySegment(segment, row, node, tree, split) {
  let r=split?classifyLine(segment):{label:row.label,cue:row.cue,flags:row.flags};
  let flags=[...r.flags];
  const override=(label,match,flag)=>{r={label,cue:match?{start:match.index,end:match.index+match[0].length}:r.cue,flags:r.flags};flags.push(flag)};
  // Source contexts are not proof of legal priority.
  if(row.flags.includes("illustrative_context")){
    // Preserve all examples. Only highlight clearly instructional language,
    // with a separate review flag, and retain the original illustration context.
    const m=/^\s*(?:But\s+)?the\s+(?:court|tribunal|Registrar|Commissioner)\s+shall\s+(?:also\s+)?(?:have regard|consider|take into account)\b/i.exec(segment);
    if(m){override("duty",m,"possible_instruction_in_illustration");flags.push("illustrative_context");}
    else return {label:"illustration",cue:null,flags:[...new Set([...flags,"illustrative_context"])],effect:"illustration"};
  }else if(row.flags.includes("appended_note_context"))return {label:"embedded",cue:null,flags:[...new Set([...flags,"appended_note_context"])],effect:"modifier"};
  else {
    let m;
    if((m=/\bit\s+is\s+said\s+that\s+the\b/i.exec(segment)))override("definition",m,"implicit_definition");
    else if((m=/\b(?:commencement\s+of\s+(?:an?|the)\s+(?:Act|law|subsidiary legislation)[^.;]{0,200}?\bshall\s+be|(?:Acts?|subsidiary legislation)(?:\s+and\s+subsidiary legislation)?\s+shall\s+come into operation)\b/i.exec(segment)))override("legal_effect",m,"commencement_effect");
    else if((m=/\b(?:subsections?|sections?|clauses?|articles?|provisions?)\s+[\d(a-z)][^.;]{0,160}?\bshall\s+apply\b/i.exec(segment))&&r.label==="duty")override("legal_effect",m,"applicability_effect");
    else if((m=/\bneed\s+not\s+(?:perform|pay|comply|provide|submit|lodge|give|do)\b/i.exec(segment)))override("exemption",m,"express_release");
    else if((m=/\b(?:who|which|that)\s+may\s+(?:reasonably\s+)?(?:be\s+expected|be\s+affected|be\s+required|be\s+prescribed)\b/i.exec(segment))&&r.label==="permission"&&["paragraph","subparagraph"].includes(node.kind)){
      const parent=tree.nodes.find(n=>n.id===node.parent);
      if(parent?.segments.some(s=>s.label==="duty"))override("embedded",m,"inherited_list_modifier");
    }
    if(split&&r.label==="none"&&(m=/\b(?:is|are)\s+(?:not\s+)?void\b|\b(?:is|are)\s+not\s+to\s+be\s+deemed\b/i.exec(segment)))override("legal_effect",m,"nonmodal_legal_effect");
  }
  return {label:r.label,cue:r.cue,flags:[...new Set(flags)],effect:effectKind(r.label,segment)};
}
function decomposeProvision(text) {
  const tree=parseProvision(text);
  if(!tree.supported)return {...tree,propositions:[]};
  const lines=text.split(/\r?\n/),propositions=[],rows=[],issues=[...tree.issues];
  for(const row of tree.rows){
    const line=lines[row.line-1],node=tree.nodes.find(n=>n.id===row.node);
    const {spans,issues:spanIssues}=splitSpans(line);
    issues.push(...spanIssues.map(kind=>({line:row.line,kind})));
    const ps=spans.map((s,i)=>{
      const segment=line.slice(s.start,s.end);
      const r=classifySegment(segment,row,node,tree,spans.length>1||s.start!==0);
      const leadInLines=[...row.ancestors].flatMap(id=>{
        const a=tree.nodes.find(n=>n.id===id);return a.segments.filter(x=>x.line<row.line).map(x=>x.line);
      });
      const possibleCondition=/\b(?:if|where|when|whenever|unless|provided that|subject to|notwithstanding|upon|save as)\b/gi;
      return {id:`${row.line}:${i+1}`,node:row.node,line:row.line,start:s.start,end:s.end,boundary_after:s.boundary_after,
        context:row.flags.includes("illustrative_context")?"illustration":row.flags.includes("appended_note_context")?"appended_note":"operative",
        label:r.label,effect:r.effect,cue:r.cue?{start:s.start+r.cue.start,end:s.start+r.cue.end}:null,
        flags:[...new Set([...r.flags,...spanIssues])],lead_in_candidate_lines:[...new Set(leadInLines)],
        condition_cues:[...segment.matchAll(possibleCondition)].map(m=>({start:s.start+m.index,end:s.start+m.index+m[0].length})),
        review_required:true,ir_eligible:false};
    });
    propositions.push(...ps);
    const meaningful=ps.map(p=>p.label).filter(l=>l!=="none"&&l!=="embedded"&&l!=="illustration");
    const kinds=[...new Set(meaningful)];
    let label;
    // Preserve prior compound warning if the splitting did not resolve it.
    if(row.label==="mixed"||kinds.length>1)label="mixed";
    else if(kinds.length===1)label=kinds[0];
    else label=ps.some(p=>p.label==="embedded")?"embedded":ps.some(p=>p.label==="illustration")?"illustration":"none";
    rows.push({line:row.line,old_label:row.label,label,proposition_ids:ps.map(p=>p.id),review_required:label!=="none"&&label!=="illustration",ir_eligible:false});
  }
  return {supported:true,provision:tree.provision,nodes:tree.nodes,rows,issues,propositions};
}
function evaluatePropositions(cases) {
  const totals={lines:0,positive:0,tp:0,fp:0,fn:0,exact:0,old_exact:0,old_tp:0,old_fp:0,old_fn:0,propositions:0,multi_segment_lines:0};
  const errors=[],changes=[],issues=[],effect_counts={};
  const pos=x=>x!=="none"&&x!=="illustration";
  for(const c of cases){
    const p=decomposeProvision(c.text);if(!p.supported)throw Error("Unsupported "+c.path);
    const seen=new Set(p.rows.map(r=>r.line));for(const n of Object.keys(c.labels))if(!seen.has(+n))throw Error("Missing annotation "+c.path+":"+n);
    totals.propositions+=p.propositions.length;totals.multi_segment_lines+=p.rows.filter(x=>x.proposition_ids.length>1).length;
    issues.push(...p.issues.map(x=>({path:c.path,...x})));
    for(const q of p.propositions)effect_counts[q.effect]=(effect_counts[q.effect]||0)+1;
    for(const r of p.rows){
      const g=c.labels[r.line]||"none",old=r.old_label;
      totals.lines++;totals.positive+=+pos(g);totals.tp+=+(pos(g)&&pos(r.label));totals.fp+=+(!pos(g)&&pos(r.label));totals.fn+=+(pos(g)&&!pos(r.label));totals.exact+=+(g===r.label);totals.old_exact+=+(g===old);totals.old_tp+=+(pos(g)&&pos(old));totals.old_fp+=+(!pos(g)&&pos(old));totals.old_fn+=+(pos(g)&&!pos(old));
      if(r.label!==old)changes.push({path:c.path,line:r.line,old,predicted:r.label,expected:g});
      if(r.label!==g)errors.push({path:c.path,line:r.line,predicted:r.label,expected:g});
    }
  }
  return {totals,effect_counts,errors,changes,issues};
}
function selfTest(){
  let n=0;const a=(ok,why)=>{if(!ok)throw Error(why);n++};
  let l="65. A party need not perform. The party shall restore the benefit.";
  let s=splitSpans(l);a(s.spans.length===2,"split independent sentences");
  a(s.spans.map(x=>l.slice(x.start,x.end)).join(" ")===l,"span roundtrip");
  a(splitSpans("1. See s. 4. A person shall act.").spans.length===2,"abbreviation");
  a(splitSpans("A person shall act (e.g. When requested). A person may appeal.").spans.length===2,"paren");
  a(splitSpans('A person shall state “First. Second.” in writing. A person may appeal.').spans.length===2,"quote");
  a(splitSpans('A person shall state "First. Second." in writing. A person may appeal.').spans.length===2,"straight quote");
  a(splitSpans("A person shall act: Provided that an exception applies.").spans.length===2,"proviso");
  a(splitSpans("A person shall act (unclosed. Another sentence.").issues.length===1&&splitSpans("A person shall act (unclosed. Another sentence.").spans.length===1,"ambiguous delimiter");
  let p=decomposeProvision("# Section 65. Synthetic\n"+l);
  a(p.rows[0].label==="mixed"&&p.propositions.map(x=>x.label).join(",")==="exemption,duty","mixed deontic");
  p=decomposeProvision("# Section 19. Synthetic\n19. (1) The commencement of an Act shall be its appointed date.\n(2) Acts and subsidiary legislation shall come into operation on that date.\n(3) Subsections (1) and (2) shall apply—\n(a) to relevant instruments.");
  a(p.propositions.slice(0,3).map(x=>x.effect).join(",")==="commencement,commencement,applicability","constitutive");
  p=decomposeProvision("# Section 101. Synthetic\n101. When a person bears that duty, it is said that the burden of proof lies on that person.");
  a(p.rows[0].label==="definition","implicit definition");
  p=decomposeProvision("# Section 114. Synthetic\n114. The court may presume a fact.\nILLUSTRATIONS\n(a) A shall act.\nBut the court shall also have regard to such facts.");
  a(p.rows[1].label==="illustration"&&p.rows[2].label==="duty","illustration review");
  a(p.propositions.at(-1).context==="illustration"&&p.propositions.at(-1).review_required,"context retained");
  p=decomposeProvision("# Section 213. Synthetic\n213. (2) A director shall exercise care with—\n(a) knowledge which may reasonably be expected of a director;");
  a(p.rows[1].label==="embedded"&&p.propositions[1].lead_in_candidate_lines.includes(2),"inherited context");
  a(p.propositions.every(x=>!x.ir_eligible),"promotion guard");
  a(!decomposeProvision("# Unknown\nA shall act.").supported,"unsupported input");
  p=decomposeProvision("# Section 1. Synthetic\n1. A shall act if licensed. B may appeal.");
  a(p.propositions[0].condition_cues.length===1&&p.propositions[1].condition_cues.length===0,"local conditions");
  a(p.propositions.every(x=>x.cue===null||x.cue.start>=x.start&&x.cue.end<=x.end),"cue within span");
  p=decomposeProvision("# Section 19. Synthetic\n19. A person may appeal.\nILLUSTRATIONS\n(a) A pays B. The agreement is void. C shall pay D.");
  a(p.rows[1].label==="illustration"&&p.propositions.filter(x=>x.line===4).every(x=>x.label==="illustration"),"split illustrations stay contextual");
  p=decomposeProvision("# Section 1. Synthetic\n1. A shall act.\n*NOTE—see amendment. A person may act. A person shall act.");
  a(p.rows[1].label==="embedded"&&p.propositions.filter(x=>x.line===3).every(x=>x.label==="embedded"),"split appended note stays contextual");
  return n;
}
export {splitSpans,decomposeProvision,evaluatePropositions,selfTest};
