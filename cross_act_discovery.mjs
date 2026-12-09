// Conservative discovery of named cross-Act references in leading qualifier clauses.
// No interpretation, legal validity, or paragraph-level resolution is inferred.
import {extractQuantities,verifySpans} from './quantitative_cues.mjs';
const check=(b,m)=>{if(!b)throw Error(m);};
const norm=s=>s.trim().replace(/\s+/g," ").toLowerCase();
const sectionId=s=>{const m=/^(?:s|sec)-0*(\d+)-?([a-z]*)\.md$/i.exec(s);return m?String(+m[1])+m[2].toLowerCase():null;};
const principal=/^acts\/\d{4}\/(\d+)-[^/]+$/;
function buildIndex(records){
  const titles=new Map(),folders=new Map(),unindexed=[];
  for(const r of records){
    const f=principal.exec(r.folder);check(f&&!folders.has(r.folder),"Invalid or duplicate instrument");
    const h=/^#\s+(.+?)\s+\[Act\s+(\d+)\]\s*$/i.exec(r.heading||"");
    if(!h||+h[2]!==+f[1]){unindexed.push(r.folder);folders.set(r.folder,null);continue;}
    const key=norm(h[1]),sections=new Map();
    for(const name of r.files){
      const id=sectionId(name);if(id===null)continue;
      if(!sections.has(id))sections.set(id,[]);
      sections.get(id).push(r.folder+"/"+name);
    }
    const rec={folder:r.folder,title:h[1],number:String(+h[2]),sections};
    if(!titles.has(key))titles.set(key,[]);
    titles.get(key).push(rec);folders.set(r.folder,rec);
  }
  return {titles,folders,unindexed};
}
const qualifier=/^\s*(?:\d+[a-z]*\.\s*)?(?:\([a-z0-9]+\)\s*)*(?<cue>notwithstanding|subject to)\b/di;
const reference=/\b(?<kind>subsection|section)\s+(?<section>\d+[a-z]*)(?<suffix>(?:\([a-z0-9]+\))*)\s+of\s+(?:the\s+)?(?<title>[\p{L}\p{N}][\p{L}\p{N} &'’().-]{0,120}?\bAct\s+\d{4})(?:\s+\[Act\s+(?<number>\d+)\])?/gdiu;
function scanFile(index,record){
  const folder=record.path.slice(0,record.path.lastIndexOf("/")),name=record.path.slice(folder.length+1);
  check(index.folders.has(folder)&&sectionId(name)!==null&&/^[0-9a-f]{40}$/.test(record.blob),"Invalid source file");
  const out=[];
  for(let lineNo=0;lineNo<record.lines.length;lineNo++){
    const line=record.lines[lineNo],m=qualifier.exec(line);if(!m)continue;
    const cue=norm(m.groups.cue),boundary=line.indexOf(",",m.indices[0][1]);
    const meta={source_path:record.path,source_blob:record.blob,line:lineNo+1,cue,cue_span:{start:m.indices.groups.cue[0],end:m.indices.groups.cue[1]},review_required:true,ir_eligible:false};
    if(boundary<0){out.push({...meta,status:"deferred",reason:"no_leading_comma_boundary"});continue;}
    const prefix=line.slice(0,boundary),refs=[...prefix.matchAll(reference)];
    if(!refs.length){out.push({...meta,status:"deferred",reason:"no_supported_named_act_reference"});continue;}
    // Quantity cues on the same physical line are only association evidence.
    // Do not assume the cue qualifies the referenced provision.
    const q=extractQuantities(line,{path:record.path,blob:record.blob,line:lineNo+1,context:"reviewed_operative_anchor",boundary:"plain"});verifySpans(q,line);
    const quantity_cues=(q.candidates||[]).map(({kind,operator,amount,unit,anchor_cue,span})=>({kind,operator,amount,unit,anchor_cue,span,attachment:"unresolved_same_line_association"}));
    for(const r of refs){
      const title=norm(r.groups.title),section=r.groups.section.toLowerCase().replace(/^0+(?=\d)/,""),suffix=r.groups.suffix;
      const targets=index.titles.get(title)||[];
      const base={...meta,qualifier_span:{start:m.indices.groups.cue[0],end:boundary},reference_span:{start:r.indices[0][0],end:r.indices[0][1]},target_title:r.groups.title,target_section:section,target_suffix:suffix,quantity_cues,scope:"leading_qualifier_only_context_unreviewed"};
      if(targets.length!==1){out.push({...base,status:"deferred",reason:targets.length?"ambiguous_title":"unresolved_title"});continue;}
      const t=targets[0];
      if(r.groups.number&&String(+r.groups.number)!==t.number){out.push({...base,status:"deferred",reason:"act_number_title_mismatch"});continue;}
      if(t.folder===folder){out.push({...base,status:"deferred",reason:"same_instrument"});continue;}
      const paths=t.sections.get(section)||[];
      if(paths.length!==1){out.push({...base,target_act:t.number,status:"deferred",reason:paths.length?"ambiguous_section_file":"missing_section_file",target_paths:paths});continue;}
      out.push({...base,target_act:t.number,target_path:paths[0],status:"candidate",classification:cue==="notwithstanding"?"explicit_override_review":"explicit_dependency_review",subsection_resolution:suffix?"unverified":"not_requested"});
    }
  }
  return out;
}
function selfTest(){
  const t=[],test=(b,n)=>{check(b,n);t.push(n);};
  const f="acts/2012/753-minimum-retirement-age",g="acts/1967/177-industrial-relations",index=buildIndex([{folder:f,heading:"# Minimum Retirement Age Act 2012 [Act 753]",files:["s-008.md"]},{folder:g,heading:"# Industrial Relations Act 1967 [Act 177]",files:["s-020.md","s-002-a.md"]}]);
  const scan=(line,idx=index)=>scanFile(idx,{path:f+"/s-008.md",blob:"a".repeat(40),lines:[line]});
  const x="(6) Notwithstanding subsection (2) and any limitation period provided under subsection 20(1A) of the Industrial Relations Act 1967, a person may act within thirty days after notice.";
  const a=scan(x)[0];test(a.status==="candidate"&&a.target_act==="177"&&a.target_section==="20"&&a.target_suffix==="(1A)"&&a.target_path===g+"/s-020.md","named override and unique target file");
  test(a.quantity_cues.length===1&&a.quantity_cues[0].amount===30&&a.quantity_cues[0].attachment==="unresolved_same_line_association","quantity association not binding");
  test(x.slice(a.reference_span.start,a.reference_span.end)==="subsection 20(1A) of the Industrial Relations Act 1967","exact source span");
  test(scan("Subject to section 2A of the Industrial Relations Act 1967, a person may act.")[0].classification==="explicit_dependency_review","subject-to dependency and suffix section filename");
  test(scan("Notwithstanding subsection (2), a person may act under section 20 of the Industrial Relations Act 1967.")[0].reason==="no_supported_named_act_reference","reference outside qualifier not linked");
  test(scan("Notwithstanding any written law, a person may act.")[0].reason==="no_supported_named_act_reference","generic override deferred");
  test(scan("Notwithstanding section 20 of the Unknown Act 2000, a person may act.")[0].reason==="unresolved_title","unknown title deferred");
  test(scan("Notwithstanding section 20 of the Industrial Relations Act 1967 [Act 753], a person may act.")[0].reason==="act_number_title_mismatch","explicit number mismatch");
  test(scan("Notwithstanding section 99 of the Industrial Relations Act 1967, a person may act.")[0].reason==="missing_section_file","missing target deferred");
  test(scan("Notwithstanding section 8 of the Minimum Retirement Age Act 2012, a person may act.")[0].reason==="same_instrument","same Act not cross-Act");
  test(scan("Notwithstanding section 20 of the Industrial Relations Act 1967")[0].reason==="no_leading_comma_boundary","unconfirmed boundary deferred");
  test(scan("A person may act notwithstanding section 20 of the Industrial Relations Act 1967.").length===0,"nonleading cue outside scanner");
  const dup=buildIndex([{folder:f,heading:"# Minimum Retirement Age Act 2012 [Act 753]",files:["s-008.md"]},{folder:g,heading:"# Industrial Relations Act 1967 [Act 177]",files:["s-020.md","sec-020.md"]}]);
  test(scan(x,dup)[0].reason==="ambiguous_section_file","duplicate target files deferred");
  test(a.ir_eligible===false&&a.subsection_resolution==="unverified","no semantic promotion");
  return t;
}
function benchmark(manifest,files){
  const index=buildIndex(manifest.index),rows=[];
  for(const s of manifest.sources){
    const f=files[s.path];check(f&&f.sha===s.blob,"Source pin mismatch");
    rows.push(...scanFile(index,{path:s.path,blob:s.blob,lines:f.lines}));
  }
  const candidates=rows.filter(r=>r.status==="candidate").map(r=>({path:r.source_path,line:r.line,target_act:r.target_act,target_section:r.target_section,target_suffix:r.target_suffix,classification:r.classification}));
  check(JSON.stringify(candidates)===JSON.stringify(manifest.expected_candidates),"Frozen candidate annotation mismatch");
  return {scope:"Selected full source files; partial title/section index; no nationwide recall estimate",tests:selfTest(),totals:{source_files:manifest.sources.length,qualifier_rows:rows.length,candidates:candidates.length,deferred:rows.length-candidates.length},rows};
}
export {buildIndex,scanFile,selfTest,benchmark};
