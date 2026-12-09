// Structural evidence only. No automatic legislative IR promotion.
// Line offsets are zero-based UTF-16 code units, end exclusive.
import {classifyLine,baseline} from './rule_cues.mjs';
function parseProvision(text) {
  const lines=text.split(/\r?\n/);
  const head=lines[0]?.match(/^#\s*(Section|Article)\s+(\d+[a-z]*)\b/i);
  if(!head) return {supported:false,reason:"unsupported_provision_heading",nodes:[],rows:[]};
  const nodes=[], rows=[], issues=[];
  const root={id:"root",parent:null,kind:"provision",label:head[2].toUpperCase(),segments:[],children:[]};
  nodes.push(root);
  let stack=[root], serial=0, first=true, mode="operative";
  const add=(kind,label,parent,line,flags=[])=>{
    const duplicate=parent.children.some(id=>nodes.find(n=>n.id===id)?.label===label&&nodes.find(n=>n.id===id)?.kind===kind);
    const n={id:"n"+(++serial),parent:parent.id,kind,label,segments:[],children:[],flags:duplicate?[...flags,"duplicate_label"]:flags};
    nodes.push(n);parent.children.push(n.id);
    if(duplicate)issues.push({line,kind:"duplicate_label",node:n.id});
    return n;
  };
  const at=(kind)=>[...stack].reverse().find(n=>n.kind===kind);
  const chooseParent=(kind)=>kind==="subsection"?root:kind==="paragraph"?(at("subsection")||root):(at("paragraph")||at("subsection")||root);
  const switchTo=n=>{const chain=[n];while(chain[0].parent!==null){const p=nodes.find(x=>x.id===chain[0].parent);chain.unshift(p)}stack=chain};
  const roman=/^(?:i|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii|xiii|xiv|xv|xvi|xvii|xviii|xix|xx)$/i;
  for(let i=1;i<lines.length;i++){
    const line=lines[i],ln=i+1;
    if(!line.trim()||/^\s*#/.test(line))continue;
    if(/^\s*ILLUSTRATIONS?\s*$/i.test(line)){mode="illustration";switchTo(add("illustration_block","illustrations",root,ln));continue;}
    let start=0;
    if(first){const m=line.match(/^\s*\*?\d+[a-z]*\.\s*/i);if(m)start=m[0].length;else issues.push({line:ln,kind:"body_identifier_unconfirmed"});first=false;}
    let rest=line.slice(start);
    if(mode==="operative"&&/^\s*\*{0,2}NOTE\s*[-—–:]/i.test(rest)){
      mode="appended_note";switchTo(add("note","appended_note",root,ln,["context_requires_review"]));
    }
    let marked=false;
    if(mode==="operative"){
      // Only line-leading labels establish structural nodes. Inline references do not.
      const tokens=[];let off=0;
      while(true){const m=rest.slice(off).match(/^\s*\(([a-z0-9]+)\)\s*/i);if(!m)break;tokens.push(m[1]);off+=m[0].length;if(tokens.length>4)break;}
      for(const t of tokens){
        const label=t.toLowerCase();let kind,flags=[];
        if(/^\d+[a-z]*$/.test(label))kind="subsection";
        else if(/^[a-z]+$/.test(label)){
          const par=at("paragraph"),sub=at("subsection")||root;
          const siblings=sub.children.map(id=>nodes.find(n=>n.id===id)).filter(n=>n.kind==="paragraph");
          const prev=siblings.at(-1)?.label;
          const sequentialAlpha=label.length===1&&prev?.length===1&&label.charCodeAt(0)===prev.charCodeAt(0)+1;
          if(roman.test(label)&&par&&!sequentialAlpha){
            kind="subparagraph";
            if(label!=="i"&&!at("subparagraph"))flags.push("roman_sequence_unconfirmed");
          }else{
            kind="paragraph";
            if(roman.test(label)&&!sequentialAlpha)flags.push("roman_or_alpha_unconfirmed");
          }
        }else {kind="unresolved_label";flags.push("unsupported_label");}
        const parent=chooseParent(kind);
        if(kind==="subparagraph"&&parent.kind!=="paragraph")flags.push("missing_paragraph_parent");
        const n=add(kind,label,parent,ln,flags);switchTo(n);marked=true;
        if(flags.length)issues.push({line:ln,kind:"label_requires_review",node:n.id,flags});
      }
      if(marked)start+=off;
      rest=line.slice(start);
      // Exceptions, explanations and provisos have separate nodes. Their legal
      // attachment is explicitly unconfirmed; structural parent is not priority.
      const adjunct=rest.match(/^\s*(Exception|Explanation)\s*[-—–:]/i);
      if(adjunct)switchTo(add("adjunct",adjunct[1].toLowerCase(),root,ln,["attachment_requires_review"]));
      else if(/^\s*Provided(?:\s+further)?\s+that\b/i.test(rest)){
        const parent=at("subsection")||root;
        switchTo(add("proviso","proviso@"+ln,parent,ln,["attachment_requires_review"]));
      }
    }
    const node=stack.at(-1);
    const ancestors=stack.slice(0,-1).map(n=>n.id);
    let r=mode==="illustration"?{label:"illustration",cue:null,flags:["illustrative_context"]}:mode==="appended_note"?{label:"embedded",cue:null,flags:["appended_note_context"]}:classifyLine(line);
    if(mode==="operative"){
      const legal=/\b(?:is|are)\s+(?:not\s+)?void\b|\b(?:is|are)\s+not\s+to\s+be\s+deemed\b/i.exec(line);
      const exemption=/\b(?:the\s+provisions?|the\s+requirement|this\s+(?:section|subsection|article|clause))\b[^.;]{0,240}?\bshall\s+not\s+apply\b/i.exec(line);
      const modals=[...line.matchAll(/\b(?:shall|must|may)\b/gi)];
      const proviso=/\bprovided(?:\s+further)?\s+that\b/i.exec(line);
      const change=(label,m,flag)=>{r={label,cue:m?{start:m.index,end:m.index+m[0].length}:r.cue,flags:[...new Set([...r.flags,flag])]}};
      if(proviso&&modals.length>=2)change("mixed",proviso,"compound_proviso");
      else if(exemption)change("exemption",exemption,"express_nonapplication");
      else if(legal&&r.label==="none")change("legal_effect",legal,"nonmodal_legal_effect");
      else if(node.kind==="paragraph"&&/^\s*to\b/i.test(rest)&&r.label==="permission"){
        const parent=nodes.find(n=>n.id===node.parent);
        const parentHasDuty=parent?.segments.some(s=>s.label==="duty");
        const modifier=/\b(?:who|which|that)\s+may\b/i.exec(line);
        if(parentHasDuty&&modifier)change("embedded",modifier,"inherited_list_duty");
      }
    }
    const span={line:ln,start:0,end:line.length,label:r.label};
    node.segments.push(span);
    rows.push({line:ln,node:node.id,ancestors,...r,review_required:r.label!=="none"&&r.label!=="illustration",ir_eligible:false});
  }
  return {supported:true,provision:root.label,nodes,rows,issues};
}
function assess(cases){
  const totals={lines:0,positive:0,tp:0,fp:0,fn:0,exact:0,old_exact:0,old_tp:0,old_fp:0,old_fn:0,baseline_exact:0};
  const errors=[],structural_issues=[];let nodes=0;
  const pos=x=>x!=="none"&&x!=="illustration";
  for(const c of cases){
    const p=parseProvision(c.text);if(!p.supported)throw Error("Unsupported benchmark "+c.path);
    const seen=new Set(p.rows.map(x=>x.line));for(const ln of Object.keys(c.labels))if(!seen.has(+ln))throw Error("Missing annotation line "+c.path+":"+ln);
    const raw=c.text.split(/\r?\n/);nodes+=p.nodes.length;
    structural_issues.push(...p.issues.map(x=>({path:c.path,...x})));
    for(const r of p.rows){
      const g=c.labels[r.line]||"none",old=r.label==="illustration"?"illustration":classifyLine(raw[r.line-1]).label,b=baseline(raw[r.line-1]);
      totals.lines++;totals.positive+=+pos(g);totals.tp+=+(pos(g)&&pos(r.label));totals.fp+=+(!pos(g)&&pos(r.label));totals.fn+=+(pos(g)&&!pos(r.label));totals.exact+=+(g===r.label);totals.old_exact+=+(g===old);totals.old_tp+=+(pos(g)&&pos(old));totals.old_fp+=+(!pos(g)&&pos(old));totals.old_fn+=+(pos(g)&&!pos(old));totals.baseline_exact+=+(g===b);
      if(g!==r.label)errors.push({path:c.path,line:r.line,expected:g,predicted:r.label,flags:r.flags});
    }
  }
  return {totals,nodes,structural_issues,errors};
}
function selfTest(){
  const a=(cond,name)=>{if(!cond)throw Error(name);return 1};let checks=0;
  let p=parseProvision("# Section 5. Test\n5. (1) A person shall act if—\n(a) this is true; and\n(i) a condition;\n(ii) another condition.\n(b) another paragraph.\n(2) A person may act.\n");
  const n=ln=>p.nodes.find(n=>n.id===p.rows.find(r=>r.line===ln).node);
  checks+=a(n(3).parent===n(2).id,"paragraph parent");
  checks+=a(n(4).parent===n(3).id&&n(5).parent===n(3).id,"roman sibling");
  checks+=a(n(6).parent===n(2).id&&n(7).parent==="root","subsection reset");
  p=parseProvision("# Section 2. Test\n2. (1) A person shall act—\n(h) a condition;\n(i) next paragraph;\n(j) next paragraph.");
  checks+=a(p.nodes.find(n=>n.label==="i").kind==="paragraph","alphabetic i after h");
  p=parseProvision("# Section 2. Test\n2. A person shall act—\n(a) to help persons who may be affected.\nException—This is not to be deemed a breach.\nILLUSTRATIONS\n(a) A shall pay B.");
  checks+=a(p.rows[1].label==="embedded","embedded modifier");
  checks+=a(p.nodes.some(n=>n.kind==="adjunct"&&n.flags.includes("attachment_requires_review")),"unconfirmed exception attachment");
  checks+=a(p.rows[3].label==="illustration","illustration isolation");
  checks+=a(p.rows.every(r=>!r.ir_eligible),"no automatic promotion");
  p=parseProvision("# Article 5. Test\n5. (1) A shall act. Provided that B shall not be liable.\n(2) The provisions of Clause (1) shall not apply to X.\n(3) The agreement is void.\nExplanation—This is not to be deemed consent.");
  checks+=a(p.rows[0].label==="mixed","compound proviso");
  checks+=a(p.rows[1].label==="exemption","nonapplication");
  checks+=a(p.rows[2].label==="legal_effect"&&p.rows[3].label==="legal_effect","nonmodal legal effects");
  p=parseProvision("# Section 1. Test\n1. (1) Text.\n(a) Text.\n(a) Another.");
  checks+=a(p.issues.some(x=>x.kind==="duplicate_label"),"duplicate label");
  p=parseProvision("# Article 1. Test\n1. (1)(a) Text.\n*NOTE—see an amending Act\n(2) Other text.");
  checks+=a(p.nodes.find(n=>n.label==="a").kind==="paragraph"&&p.rows[2].label==="embedded","same-line labels and notes");
  checks+=a(!parseProvision("# Misc\nA shall act.").supported,"unsupported heading");
  return checks;
}
export {parseProvision,assess,selfTest};
