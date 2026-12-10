// Conservative Finance Act chapter/heading reconciliation; no current-law determination.
function buildFinanceIndex(readme,decls){
 const check=(b,m)=>{if(!b)throw Error(m)};
 const lines=readme.split(/\r?\n/), entries=[];
 const norm=s=>s.trim().replace(/\s+/g," ").toLowerCase();
 for(const [i,l] of lines.entries()){
  if(!/^\|\s*\[s-\d+\.md\]/i.test(l))continue;
  const m=/^\|\s*\[(s-\d+\.md)\]\((s-\d+\.md)\)\s*\|\s*Section\s+(\d+)\.\s*(.*?)\s*\|\s*$/i.exec(l);
  check(m&&m[1]===m[2]&&+m[3]===+m[1].match(/\d+/)[0],"Unconfirmed TOC row");
  check(+m[3]===entries.length+1,"Nonsequential TOC");
  entries.push({n:+m[3],file:m[1],heading:m[4],line:i+1});
 }
 check(entries.length>1,"No TOC");
 const chapterStarts=entries.filter(x=>/^Commencement of amendments? to the /i.test(x.heading));
 const chapters=[];
 for(const d of decls){
  const start=chapterStarts.find(x=>x.n===d.start),entry=entries.find(x=>x.n===d.start+1);
  check(start&&entry&&entry.file===d.file,"Unconfirmed declaration position");
  const title=norm(d.title),head=norm(start.heading.replace(/^Commencement of amendments? to the /i,""));
  check(title===head||title.startsWith(head+" "),"Chapter title mismatch");
  const lines=d.text.split(/\r?\n/);
  check(norm(lines[0])===norm("# Section "+entry.n+". "+entry.heading),"Declaration heading mismatch");
  const line=lines[d.line-1],pattern=/\bwhich\s+(?:is referred to as|in this Chapter is referred to as)\s+(?:the\s+)?["“³]?(?:the\s+)?(principal Act|Ordinance)["”´]?\s*(?:in this Chapter)?\s*,\s*is amended\b/i;
  const match=pattern.exec(line||"");
  check(match&&/\bin this Chapter\b/i.test(match[0])&&norm(match[1])===norm(d.alias)&&norm(line.slice(0,match.index)).includes(title),"Explicit principal designation not verified");
  const end=(chapterStarts.find(x=>x.n>start.n)?.n??entries.length+1)-1;
  chapters.push({start:start.n,end,title:d.title,act:d.act??null,alias:d.alias,declaration:{file:d.file,line:d.line,blob:d.blob},toc_line:start.line});
 }
 check(new Set(chapters.map(c=>c.start)).size===chapters.length,"Duplicate chapter designation");
 return {entries,chapters};
}
function resolveFinance(text,anchor,idx,targetIndex){
 const defer=(reason)=>({status:"deferred",reason,review_required:true,ir_eligible:false});
 const ls=text.split(/\r?\n/),name=anchor.source.split("/").at(-1),entry=idx.entries.find(x=>x.file===name);
 const norm=s=>s.trim().replace(/\s+/g," ").toLowerCase();
 if(!entry||norm(ls[0])!==norm("# Section "+entry.n+". "+entry.heading))return defer("source_heading_mismatch");
 const line=ls[anchor.line-1];if(!line)return defer("missing_source_line");
 const refs=[];
 const regex=/\bsections?\s+(\d+[a-z]*(?:\s*(?:,\s*|,?\s+(?:and|or)\s+)\d+[a-z]*)*)\b/gdi;
 for(const m of line.matchAll(regex)){
  const [a,b]=m.indices[1];
  for(const t of line.slice(a,b).matchAll(/\d+[a-z]*/gi))if(t[0].toUpperCase()===anchor.target.toUpperCase())refs.push({start:a+t.index,end:a+t.index+t[0].length,reference_start:m.index,reference_end:m.index+m[0].length});
 }
 if(refs.length!==1)return defer("reference_occurrence_not_unique");
 const span=refs[0],meta={source:anchor.source,source_blob:anchor.source_blob,baseline_source_sha256:anchor.source_sha256,line:anchor.line,target:anchor.target,span,review_required:true,ir_eligible:false};
 const next=idx.entries.find(x=>x.n===entry.n+1);
 if(next&&anchor.line===ls.findLastIndex(x=>x.trim())+1&&/^(?:Amendment of|Deletion of|New) sections? \d+[a-z]*$/i.test(next.heading)){
  const trim=line.trimEnd(),n=trim.length-next.heading.length,prefix=trim.slice(0,n);
  if(n>=0&&norm(trim.slice(n))===norm(next.heading)&&span.start>=n&&(!prefix.trim()||/[.!?]["”´’']*[.!?]?\s+$/.test(prefix))){
   return {...meta,status:"next_heading_artifact",heading_span:{start:n,end:trim.length},next:{file:next.file,n:next.n,toc_line:next.line,heading:next.heading}};
  }
 }
 const chapter=idx.chapters.find(c=>c.start<=entry.n&&entry.n<=c.end);
 if(!chapter)return defer("chapter_scope_unconfirmed");
 const first=ls.slice(1).find(x=>x.trim())||"";
 const tail=line.slice(span.reference_end);
 const explicit=norm(tail).startsWith("respectively of the "+norm(chapter.title)+" ")||norm(tail).startsWith("of the "+norm(chapter.title)+" ");
 const alias=chapter.alias.toLowerCase();
 if(!explicit&&!(entry.n>chapter.start&&new RegExp("^"+entry.n+"\\.\\s+.*\\b"+alias+"\\b.*\\bis amended\\b","i").test(first)))return defer("amendment_instruction_unconfirmed");
 // Restrict propagation to source lines with no competing named instrument.
 const named=[...line.matchAll(/\b(?:Act|Ordinance)\s+\d{4}\b/gi)];
 if(!explicit&&named.length)return defer("competing_named_instrument");
 const principal={title:chapter.title,act:chapter.act,start:chapter.start,end:chapter.end,declaration:chapter.declaration,toc_line:chapter.toc_line};
 const record=targetIndex.records.find(r=>r.heading.toLowerCase()===("# "+chapter.title+" [Act "+chapter.act+"]").toLowerCase());
 const id=s=>{const m=/^(?:s|sec)-0*(\d+)-?([a-z]*)\.md$/i.exec(s);return m?String(+m[1])+m[2].toUpperCase():null;};
 const target_paths=record?record.files.filter(f=>id(f.name)===anchor.target.toUpperCase()).map(f=>({path:record.folder+"/"+f.name,blob:f.blob})):[];
 return {...meta,status:"cross_instrument_amendment_context",principal,context:explicit?"explicit_named_historical_reference":"principal_act_amendment",target_state:!record?"instrument_not_in_selected_index":target_paths.length===1?"target_file_present":target_paths.length?"ambiguous_target_files":"target_file_missing",target_paths,scope:"Historical amendment context only; legal effect and version alignment unverified"};
}
function selfTest(){
 const assert=(b,m)=>{if(!b)throw Error(m);return 1};let n=0;
 const toc="# Finance Act 1994 [Act 513]\n| [s-001.md](s-001.md) | Section 1. Short title |\n| [s-002.md](s-002.md) | Section 2. Commencement of amendments to the Income Tax Act 1967 |\n| [s-003.md](s-003.md) | Section 3. Amendment of section 2 |\n| [s-004.md](s-004.md) | Section 4. New section 65B |\n| [s-005.md](s-005.md) | Section 5. Commencement of amendments to the Stamp Act 1949 |";
 const d={start:2,title:"Income Tax Act 1967",act:"53",alias:"principal Act",file:"s-003.md",line:3,blob:"a".repeat(40),text:"# Section 3. Amendment of section 2\n\n3. The Income Tax Act 1967, which is referred to as the ³principal Act´ in this Chapter, is amended in section 2."};
 const idx=buildFinanceIndex(toc,[d]),ti={records:[{folder:"acts/1967/53-demo",heading:"# Income Tax Act 1967 [Act 53]",files:[{name:"s-065-a.md",blob:"b".repeat(40)}]}]};
 const source="acts/1994/513-demo/s-003.md",base={source,line:4,target:"65B",source_blob:"a".repeat(40),source_sha256:"0".repeat(64)};
 const r=resolveFinance(d.text+"\nNew section 65B",base,idx,ti);
 n+=assert(r.status==="next_heading_artifact","exact next heading");
 n+=assert(resolveFinance(d.text+" New section 65B",{...base,line:3},idx,ti).status==="next_heading_artifact","inline trailing heading");
 n+=assert(resolveFinance(d.text+"\nNew section 65B\nAnother sentence",base,idx,ti).status!=="next_heading_artifact","nonterminal heading");
 n+=assert(resolveFinance(d.text+"\nWords New section 65B",base,idx,ti).status!=="next_heading_artifact","no unconfirmed inline boundary");
 const s="# Section 4. New section 65B\n\n4. The principal Act is amended by inserting after section 65A the following section:";
 const a={...base,source:source.replace("003","004"),line:3,target:"65A"};
 const x=resolveFinance(s,a,idx,ti);
 n+=assert(x.status==="cross_instrument_amendment_context"&&x.target_state==="target_file_present"&&x.principal.act==="53","named chapter and target");
 n+=assert(resolveFinance(s,a,idx,{records:[]}).target_state==="instrument_not_in_selected_index","unindexed target");
 n+=assert(resolveFinance(s.replace("principal Act","other Act"),a,idx,ti).status==="deferred","alias required");
 n+=assert(resolveFinance(s.replace("the following section:","section 65A."),a,idx,ti).reason==="reference_occurrence_not_unique","ambiguous occurrence");
 n+=assert(resolveFinance(s+" Income Tax Act 1967.",a,idx,ti).reason==="competing_named_instrument","competing title deferred");
 let threw=false;try{buildFinanceIndex(toc,[{...d,title:"Other Act 1967"}])}catch{threw=true}n+=assert(threw,"wrong chapter title");
 threw=false;try{buildFinanceIndex(toc,[{...d,text:d.text.replace("in this Chapter","in this Act")}])}catch{threw=true}n+=assert(threw,"chapter designation required");
 threw=false;try{buildFinanceIndex(toc,[{...d,text:d.text.replace(" in this Chapter","")}])}catch{threw=true}n+=assert(threw,"missing chapter phrase rejected");
 n+=assert(x.review_required&&!x.ir_eligible,"no promotion");
 return n;
}
export {buildFinanceIndex,resolveFinance,selfTest};
