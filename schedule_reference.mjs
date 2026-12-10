// Review-only scope reconstruction for a named-Act schedule table.
function parseSchedule(text,index,anchor){
  const defer=(reason,detail={})=>({status:"deferred",reason,detail,review_required:true,ir_eligible:false});
  const lines=text.split(/\r?\n/);
  const starts=lines.flatMap((s,i)=>/^\s*Second Schedule\s*$/i.test(s)?[i]:[]);
  if(starts.length!==1)return defer("schedule_boundary_unconfirmed");
  const start=starts[0],next=[];
  for(let i=start+1;i<lines.length&&next.length<3;i++)if(lines[i].trim())next.push(i);
  if(next.length!==3||!/^\s*\[Section 2\]\s*$/i.test(lines[next[0]])||!/^\s*RELEVANT WRITTEN LAWS\s*$/i.test(lines[next[1]])||!/^\s*No\.\s+Written Laws\s+Description\s*$/i.test(lines[next[2]]))return defer("schedule_heading_unconfirmed");
  const rows=[];
  for(let i=next[2]+1;i<lines.length;i++){
    if(/^\s*(?:Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth)\s+Schedule\s*$/i.test(lines[i]))break;
    const m=/^\s*(\d+)\.\s+/.exec(lines[i]);
    if(m){
      if(+m[1]!==rows.length+1)return defer("nonsequential_row",{line:i+1});
      rows.push({number:+m[1],lines:[{line:i+1,start:m[0].length,text:lines[i].slice(m[0].length)}]});
    }else if(lines[i].trim()){
      if(!rows.length)return defer("unattached_schedule_text",{line:i+1});
      rows.at(-1).lines.push({line:i+1,start:0,text:lines[i]});
    }
  }
  if(!rows.length)return defer("no_schedule_rows");
  const matches=rows.filter(r=>r.lines.some(l=>l.line===anchor.line));
  if(matches.length!==1)return defer("reference_outside_schedule");
  const row=matches[0],rowLine=row.lines.find(l=>l.line===anchor.line);
  // A row must identify exactly one Act. Offsets remain physical source coordinates.
  const markers=row.lines.flatMap(l=>[...l.text.matchAll(/\[\s*Act\s+(\d+)\s*\]/gi)].map(m=>({number:String(+m[1]),line:l.line,start:l.start+m.index,end:l.start+m.index+m[0].length})));
  if(markers.length!==1)return defer("ambiguous_act_marker",{row:row.number,count:markers.length});
  const marker=markers[0];
  const records=index.records.filter(r=>r.number===marker.number),unknown=index.unindexed.filter(r=>r.number===marker.number);
  if(records.length+unknown.length!==1)return defer("act_not_uniquely_indexed",{act:marker.number});
  const record=records[0]||unknown[0],titleTokens=[...record.title.matchAll(/[\p{L}\p{N}]+/gu)].map(m=>m[0].toLowerCase());
  const before=[];
  for(const l of row.lines){
    if(l.line>marker.line)break;
    const t=l.line===marker.line?l.text.slice(0,marker.start-l.start):l.text;
    for(const m of t.matchAll(/[\p{L}\p{N}]+/gu))before.push({value:m[0].toLowerCase(),line:l.line,start:l.start+m.index,end:l.start+m.index+m[0].length});
  }
  // Title may be contiguous at the beginning or split into two pieces by the
  // flattened description column. Require a unique prefix/suffix alignment.
  const alignments=new Map();
  for(let k=1;k<=titleTokens.length;k++){
    if(before.length<titleTokens.length||!titleTokens.slice(0,k).every((t,i)=>before[i]?.value===t))continue;
    const tail=titleTokens.length-k,tailStart=before.length-tail;
    if(tailStart<k||!titleTokens.slice(k).every((t,i)=>before[tailStart+i]?.value===t))continue;
    const ids=[...Array.from({length:k},(_,i)=>i),...Array.from({length:tail},(_,i)=>tailStart+i)];
    alignments.set(ids.join(","),ids);
  }
  if(alignments.size!==1)return defer("act_title_alignment_unconfirmed",{row:row.number,act:marker.number,alignments:alignments.size});
  const titleSpans=[...alignments.values()][0].map(i=>{const {line,start,end}=before[i];return {line,start,end}});
  const ref=/\bsections?\s+(\d+[a-z]*(?:\s*(?:,\s*|,?\s+(?:and|or)\s+)\d+[a-z]*)*)\b/gdi;
  const candidates=[];
  const original=lines[anchor.line-1];
  for(const m of original.matchAll(ref)){
    const [a,b]=m.indices[1];
    for(const token of original.slice(a,b).matchAll(/\d+[a-z]*/gi)){
      if(token[0].toUpperCase()===anchor.target.toUpperCase())candidates.push({line:anchor.line,start:a+token.index,end:a+token.index+token[0].length,reference_span:{line:anchor.line,start:m.index,end:m.index+m[0].length}});
    }
  }
  if(candidates.length!==1)return defer("baseline_occurrence_not_unique",{matches:candidates.length});
  const span=candidates[0];
  // Reject a token that crosses into a title or Act marker; title tokens are not sections.
  const titleOverlap=titleSpans.filter(x=>x.line===span.line&&x.start<span.end&&span.start<x.end);
  const exactTitle=titleOverlap.some(x=>x.start===span.start&&x.end===span.end);
  const meta={source:anchor.source,line:anchor.line,target:anchor.target,source_blob:anchor.source_blob,schedule_line:start+1,row:row.number,row_lines:row.lines.map(x=>x.line),act:marker.number,act_marker:marker,title_spans:titleSpans,reference_token:span,review_required:true,ir_eligible:false};
  if(titleOverlap.length)return exactTitle&&/^\d{4}$/.test(anchor.target)?{...meta,status:"title_year_artifact",target_paths:[]}:{...meta,status:"deferred",reason:"partial_title_overlap"};
  if(marker.line===span.line&&marker.start<span.end&&span.start<marker.end)return {...meta,status:"deferred",reason:"act_marker_overlap"};
  if(!records.length)return {...meta,status:"cross_act_instrument_unindexed",target_paths:[]};
  const norm=s=>{const m=/^(?:s|sec)-0*(\d+)-?([a-z]*)\.md$/i.exec(s);return m?String(+m[1])+m[2].toUpperCase():null;};
  const targetFiles=record.files.filter(f=>norm(f.name)===anchor.target.toUpperCase()).map(f=>({path:record.folder+"/"+f.name,blob:f.blob}));
  return {...meta,status:targetFiles.length===1?"cross_act_target_file_present":targetFiles.length?"cross_act_target_file_ambiguous":"cross_act_target_file_missing",target_paths:targetFiles,scope:"Row-level named-instrument resolution only; target version, legal effect and section state unverified"};
}
function selfTest(){
  let tests=0;const test=(b,m)=>{if(!b)throw Error(m);tests++};
  const f={number:"716",title:"Wildlife Conservation Act 2010",folder:"acts/2010/716-demo",files:[{name:"s-025-a.md",blob:"1".repeat(40)},{name:"s-029.md",blob:"2".repeat(40)}]};
  const index={records:[f],unindexed:[]};
  const head="# Section 25\nSecond Schedule\n[Section 2]\nRELEVANT WRITTEN LAWS\nNo. Written Laws Description\n";
  const line=" Sections 9, 11, 25a, 29, 2010 [Act 716] 62 and 65";
  const src=head+"1. Wildlife Conservation Act\n"+line;
  const a={source:"acts/2024/860-demo/s-025.md",source_blob:"a".repeat(40),line:7,target:"25A"};
  const r=parseSchedule(src,index,a);
  test(r.status==="cross_act_target_file_present"&&r.act==="716"&&r.target_paths[0].path.endsWith("s-025-a.md"),"split title and alpha section");
  test(parseSchedule(src,index,{...a,target:"2010"}).status==="title_year_artifact","year inside title rejected");
  test(parseSchedule(src,index,{...a,target:"11"}).status==="cross_act_target_file_missing","named target missing distinguished");
  test(parseSchedule(src,{records:[],unindexed:[{number:"716",title:f.title}]},a).status==="cross_act_instrument_unindexed","missing instrument distinguished");
  test(parseSchedule(src.replace("[Act 716]","[Act 716] [Act 333]"),index,a).reason==="ambiguous_act_marker","ambiguous row marker");
  test(parseSchedule(src.replace("1. Wildlife","2. Wildlife"),index,a).reason==="nonsequential_row","sequence required");
  test(parseSchedule(src.replace("Second Schedule","Third Schedule"),index,a).reason==="schedule_boundary_unconfirmed","scope boundary");
  test(parseSchedule(src.replace("RELEVANT WRITTEN LAWS","OTHER THINGS"),index,a).reason==="schedule_heading_unconfirmed","heading scope");
  test(parseSchedule(src.replace("Wildlife Conservation Act","Different Act"),index,a).reason==="act_title_alignment_unconfirmed","title mismatch deferred");
  test(parseSchedule(src.replace("25a, 29","25a, 25a, 29"),index,a).reason==="baseline_occurrence_not_unique","duplicate reference occurrence");
  test(parseSchedule(src,{records:[{...f,files:[...f.files,{name:"sec-025a.md",blob:"3".repeat(40)}]}],unindexed:[]},a).status==="cross_act_target_file_ambiguous","ambiguous target files");
  test(parseSchedule(src,index,{...a,line:2}).reason==="reference_outside_schedule","out of schedule");
  const intact=head+"1. Wildlife Conservation Act 2010 [Act 716] Sections 25a and 29";
  test(parseSchedule(intact,index,{...a,line:6}).status==="cross_act_target_file_present","intact title");
  test(r.ir_eligible===false&&r.review_required===true,"no promotion");
  return tests;
}
export {parseSchedule,selfTest};
