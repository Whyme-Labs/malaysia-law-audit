// Narrow source-bound commencement list consistency audit.
function auditLists(text){
 const ls=text.split(/\r?\n/);
 const patterns=[
 /^3\.\s+\(1\)\s+Except for sections (?<ids>\d+(?:,\s*\d+)*\s+and\s+\d+), the provisions of this Chapter shall have effect for the year of assessment 1984 and subsequent years of assessment\.$/i,
 /^\(2\)\s+Sections (?<ids>\d+(?:,\s*\d+)*\s+and\s+\d+) shall be deemed to have come into force on 21 October 1983\.$/i,
 /^\(3\)\s+Section (?<ids>\d+) shall be deemed to have come into force on 1 January 1984\.$/i,
 /^\(4\)\s+Sections (?<ids>\d+(?:,\s*\d+)*\s+and\s+\d+) shall have effect for the year of assessment 1984 and subsequent years of assessment:$/i
 ];
 const sets=patterns.map((p,i)=>{
   const matches=ls.flatMap((line,j)=>{const m=p.exec(line);return m?[{subsection:i+1,line:j+1,ids:m.groups.ids.match(/\d+/g).map(Number)}]:[]});
   if(matches.length!==1)throw Error("Unconfirmed subsection "+(i+1));
   if(new Set(matches[0].ids).size!==matches[0].ids.length)throw Error("Duplicate section identifier");
   return matches[0];
 });
 const excluded=sets[0].ids,specified=sets.slice(1).flatMap(s=>s.ids);
 const sorted=a=>[...a].sort((a,b)=>a-b);
 return {sets,excluded_count:excluded.length,specified_count:specified.length,uncovered:sorted(excluded.filter(id=>!specified.includes(id))),unexpected:sorted([...new Set(specified.filter(id=>!excluded.includes(id)))]),duplicate_special_assignments:sorted([...new Set(specified.filter((id,i)=>specified.indexOf(id)!==i))]),scope:"Literal section-list consistency within Act 293 s3 only; not a conclusion about default legal commencement"};
}
function generateLean(result){
 const ids=a=>"["+a.join(", ")+"]";
 const e=result.sets[0].ids,s=result.sets.slice(1).flatMap(x=>x.ids);
 return [
 "-- Source-bound literal list audit; no claim of legal effect.",
 "namespace Finance293Commencement",
 "def excluded : List Nat := "+ids(e),
 "def specified : List Nat := "+ids(s),
 "def uncovered : List Nat := excluded.filter (fun n => !(specified.contains n))",
 "def unexpected : List Nat := specified.filter (fun n => !(excluded.contains n))",
 "theorem uncovered_identifiers : uncovered = "+ids(result.uncovered)+" := by decide",
 "theorem unexpected_identifiers : unexpected = "+ids(result.unexpected)+" := by decide",
 "def hypotheticalRepair : List Nat := specified.map (fun n => if n == 2 then 22 else n)",
 "theorem repair_covers_exclusions : excluded.all (fun n => hypotheticalRepair.contains n) = true := by decide",
 "theorem repair_has_no_extra_identifiers : hypotheticalRepair.all (fun n => excluded.contains n) = true := by decide",
 "-- HypotheticalRepair is a proposed one-token change, not enacted law.",
 "end Finance293Commencement",""
 ].join("\n");
}
function selfTest(text){
 const a=(b,n)=>{if(!b)throw Error(n);return 1};let n=0;
 const r=auditLists(text);
 n+=a(JSON.stringify(r.uncovered)==="[22]","omitted exception");
 n+=a(JSON.stringify(r.unexpected)==="[2]","unexpected target");
 n+=a(r.duplicate_special_assignments.length===0,"no duplicate special assignment");
 const fixed=auditLists(text.replace("21 and 2 shall","21 and 22 shall"));
 n+=a(fixed.uncovered.length===0&&fixed.unexpected.length===0,"hypothetical repair balances lists");
 let failed=false;try{auditLists(text.replace("21 and 2 shall","21, 21 and 2 shall"))}catch{failed=true}n+=a(failed,"duplicate identifier deferred");
 failed=false;try{auditLists(text.replace("21 October 1983","22 October 1983"))}catch{failed=true}n+=a(failed,"changed date requires review");
 failed=false;try{auditLists(text.replace("(3) Section 7","(3) Section 7 or 22"))}catch{failed=true}n+=a(failed,"unsupported arrangement deferred");
 n+=a(generateLean(r).includes("uncovered = [22]")&&generateLean(r).includes("unexpected = [2]"),"proof source contains literal sets");
 return n;
}
export {auditLists,generateLean,selfTest};
