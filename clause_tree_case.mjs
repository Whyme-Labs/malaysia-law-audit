// Case-preserving structural parser derived from frozen v0.11; source spans remain review-only.
import {classifyLine} from './rule_cues.mjs';
function parseProvisionCase(text) {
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
  const chooseParent=(kind)=>kind==="subsection"?root:kind==="paragraph"?(at("subsection")||root):kind==="subparagraph"?(at("paragraph")||at("subsection")||root):kind==="subsubparagraph"?(at("subparagraph")||at("paragraph")||root):stack.at(-1);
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
        const label=/^\d/.test(t)?t.toLowerCase():t;let kind,flags=[];
        if(/^\d+[a-z]*$/.test(label))kind="subsection";
        else if(/^[A-Z]+$/.test(label)){
          const romanParent=at("subparagraph");
          if(romanParent){
            kind="subsubparagraph";
            const siblings=romanParent.children.map(id=>nodes.find(n=>n.id===id)).filter(n=>n.kind==="subsubparagraph");
            const prev=siblings.at(-1)?.label;
            if(!prev&&label!=="A"||prev&&(prev.length!==1||label.length!==1||label.charCodeAt(0)!==prev.charCodeAt(0)+1))flags.push("uppercase_sequence_unconfirmed");
          }else{
            kind="unresolved_label";flags.push("uppercase_without_subparagraph");
          }
        }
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
        if(kind==="subsubparagraph"&&parent.kind!=="subparagraph")flags.push("missing_subparagraph_parent");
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
function selfTestCase(){
  let count=0;const a=(ok,why)=>{if(!ok)throw Error(why);count++};
  const chain=(p,line)=>{const r=p.rows.find(r=>r.line===line);return [...r.ancestors,r.node].map(id=>{const n=p.nodes.find(n=>n.id===id);return n.kind+":"+n.label})};
  let p=parseProvisionCase("# Section 40. Test\n40. (1) A person shall not act except if—\n(a) consent exists;\n(b) the action is necessary—\n(i) for a permitted purpose;\n(ii) if—\n(A) a condition applies; or\n(B) a different condition applies;\n(iii) another reason;\n(iv) for a specified purpose by—\n(A) an authorised person; or\n(B) a qualified person;\n(v) a further reason;\n(c) a further ground.\n(2) A person may appeal.");
  const base=["provision:40","subsection:1","paragraph:b"];
  a(JSON.stringify(chain(p,7))===JSON.stringify([...base,"subparagraph:ii","subsubparagraph:A"]),"uppercase A nested");
  a(JSON.stringify(chain(p,8))===JSON.stringify([...base,"subparagraph:ii","subsubparagraph:B"]),"uppercase B sibling");
  a(JSON.stringify(chain(p,9))===JSON.stringify([...base,"subparagraph:iii"]),"return to roman parent");
  a(JSON.stringify(chain(p,11))===JSON.stringify([...base,"subparagraph:iv","subsubparagraph:A"]),"uppercase restart under new roman clause");
  a(JSON.stringify(chain(p,12))===JSON.stringify([...base,"subparagraph:iv","subsubparagraph:B"]),"fourth level sibling");
  a(JSON.stringify(chain(p,13))===JSON.stringify([...base,"subparagraph:v"]),"return after second list");
  a(chain(p,14).join("/")==="provision:40/subsection:1/paragraph:c","paragraph reset");
  a(chain(p,15).join("/")==="provision:40/subsection:2","subsection reset");
  a(p.issues.length===0,"no false duplicate labels");
  p=parseProvisionCase("# Section 2. Test\n2. (1) A person shall act—\n(h) text;\n(i) text;\n(j) text.");
  a(chain(p,4).at(-1)==="paragraph:i","lowercase alphabetic i");
  p=parseProvisionCase("# Section 3. Test\n3. (1) Text.\n(A) Unconfirmed uppercase.\n(B) Unconfirmed uppercase.");
  a(p.issues.filter(x=>x.flags?.includes("uppercase_without_subparagraph")).length===2,"orphan uppercase deferred");
  a(p.nodes.filter(x=>x.kind==="unresolved_label").length===2,"no silent lowercasing");
  p=parseProvisionCase("# Section 3. Test\n3. (1)(a)(i)(B) Unexpected start.\n(D) Another gap.");
  a(p.issues.filter(x=>x.flags?.includes("uppercase_sequence_unconfirmed")).length===2,"unconfirmed uppercase sequence");
  p=parseProvisionCase("# Section 3. Test\n3. (1)(a)(i)(A) Text.\n(A) Duplicate.");
  a(p.issues.some(x=>x.kind==="duplicate_label"),"duplicate within same parent retained");
  p=parseProvisionCase("# Section 3. Test\n3. (1)(a)(i)(A) Text.\n(B) Text.");
  a(chain(p,2).length===5&&chain(p,3).length===5,"combined labels");
  a(p.rows.every(r=>!r.ir_eligible),"no automatic promotion");
  return count;
}
export {parseProvisionCase,selfTestCase};
