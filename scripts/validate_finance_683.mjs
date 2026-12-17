// Replay v0.28 and cross-version reference conservation on an exact local checkout.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {buildFinanceIndex} from '../finance_scope.mjs';
import {buildScope,verifyOperations,classifyAnchor,selfTest} from '../finance_683_review.mjs';
import {baselineDiagnostics,reconcileLedger,ledgerSelfTest} from '../missing_reference_ledger.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const hash256=b=>createHash('sha256').update(b).digest('hex');
const pin=(p,h)=>{const b=read(p);assert.equal(blob(b),h,p);return JSON.parse(b.toString('utf8'));};
const mPath='formal/finance-683-review.json',iPath='formal/finance-683-scope-index.json';
const test=json('formal/finance-683-test-report.json'),ledger=json('formal/missing-reference-ledger-report.json');
const m=pin(mPath,test.manifest_blob),index=pin(iPath,test.scope_index_blob);
assert.equal(blob(read('finance_683_review.mjs')),test.core_blob);
assert.equal(blob(read('finance_scope.mjs')),'2e8d9dc48d4d0a70af5c789f8b12f595cf727f8f');
assert.equal(blob(read('missing_reference_ledger.mjs')),ledger.core_blob);
assert.equal(m.revision,'e2e0370cae38ddf8a944581bbabdbce4c56377a6');
assert.equal(m.baseline_commit,'cc9c6003edaab46ffa45c980b43f3d017c9fd74a');
assert.equal(ledger.revision,m.revision);
assert.equal(ledger.baseline_commit,m.baseline_commit);
assert.equal(m.folder,'acts/2007/683-finance');
assert.equal(process.argv.length,3,'Usage: node scripts/validate_finance_683.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
const git=(...args)=>execFileSync('git',['-C',corpus,...args],{encoding:'utf8',maxBuffer:32*1024*1024});
assert.equal(git('rev-parse','HEAD').trim(),m.revision);
assert.equal(git('status','--porcelain').trim(),'');
const sourceCache=new Map();
function source(file){
  assert(/^(?:s-\d+\.md|README\.md)$/.test(file),'Unexpected source filename');
  const path=m.folder+'/'+file,expected=file==='README.md'?m.readme_blob:m.source_pins[file];
  assert(expected,'Missing source pin '+file);
  const p=realpathSync(resolve(corpus,path)),rel=relative(corpus,p);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel),'Path outside corpus');
  if(!sourceCache.has(file)){
    const raw=readFileSync(p);assert.equal(blob(raw),expected,path);
    assert.equal(git('rev-parse','HEAD:'+path).trim(),expected,path);
    sourceCache.set(file,{raw,text:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw)});
  }
  return sourceCache.get(file);
}
const text=f=>source(f).text;
for(const f of Object.keys(m.source_pins))source(f);
assert.deepEqual(buildScope(m,text('README.md'),text,buildFinanceIndex),index);
assert.equal(index.chapters.length,test.scope_chapters);
assert.equal(verifyOperations(m,text,index).length,test.operation_evidence_passed);
const baseline=pin(m.baseline_path,m.baseline_blob);
const checked=selfTest(m,baseline.candidates);
assert.deepEqual(checked.result,test.result);
assert.deepEqual(checked.negative_controls,test.negative_controls);
let classifications=0;
for(const c of m.cases){
 const f=c.source.split('/').at(-1),s=source(f);
 assert.equal(hash256(s.raw),c.source_sha256,c.source);
 const actual=classifyAnchor(c,s.text,index,m.operations,text('s-038.md'));
 for(const [k,v] of Object.entries(actual))assert.deepEqual(v,c[k],c.source+':'+c.line+' '+k);
 classifications++;
}
assert.equal(classifications,test.source_classifications_passed);
const operationMutationChecks=[];
function rejectOperation(name,fn){assert.throws(fn);operationMutationChecks.push(name);}
rejectOperation('deletion text changed',()=>verifyOperations(m,f=>f==='s-024.md'?text(f).replace('deleting section 110a','deleting section 110c'):text(f),index));
rejectOperation('insertion anchor changed',()=>verifyOperations(m,f=>f==='s-025.md'?text(f).replace('after section 110a','after section 110c'):text(f),index));
rejectOperation('inserted label changed',()=>verifyOperations(m,f=>f==='s-022.md'?text(f).replace(/^109e\./m,'109f.'):text(f),index));
rejectOperation('interaction reversed',()=>verifyOperations({...m,operation_interaction:{...m.operation_interaction,deletion_section:25,insertion_section:24}},text,index));
assert.deepEqual(operationMutationChecks,test.operation_mutation_checks);
const base='results/2026-12-09-e2e0370cae38-v06-v07/structural/';
assert.equal(execFileSync('git',['-C',root,'rev-parse','HEAD:'+base.replace(/\/$/,'')],{encoding:'utf8'}).trim(),ledger.baseline_tree,'Frozen full baseline tree drift');
assert.equal(execFileSync('git',['-C',root,'status','--porcelain','--',base],{encoding:'utf8'}).trim(),'','Baseline working tree drift');
const summary=pin(base+'summary.json',ledger.baseline_summary_blob);
assert.equal(summary.revision,m.revision);
const reports=['formal/schedule-reference-report.json','formal/finance-reference-report.json',mPath].map(p=>pin(p,ledger.review_report_blobs[p]));
const selected=Object.entries(ledger.baseline_cluster_blobs).flatMap(([instrument,h])=>pin(base+'instruments/'+instrument+'.json',h).candidates.filter(c=>c.kind==='missing_from_snapshot'));
assert.equal(selected.length,ledger.selected_baseline_occurrences);
const total=summary.candidate_counts.missing_from_snapshot;
const replay=ledgerSelfTest(reports,selected,total,false);
assert.deepEqual(replay.result,ledger.result);
assert.deepEqual(replay.negative_controls,ledger.negative_controls);
assert.deepEqual(replay.positive_controls,ledger.positive_controls);
const all=[],instruments=new Set(),counts={missing_from_snapshot:0,inactive_or_empty_target:0};
function walk(dir){
 for(const e of readdirSync(dir,{withFileTypes:true})){
  const p=resolve(dir,e.name);
  if(e.isDirectory())walk(p);
  else if(e.isFile()&&e.name.endsWith('.json')){
   const j=JSON.parse(readFileSync(p,'utf8'));
   assert(!instruments.has(j.instrument),'Duplicate instrument');instruments.add(j.instrument);
   for(const c of j.candidates){assert(Object.hasOwn(counts,c.kind),'Unexpected candidate kind');counts[c.kind]++;if(c.kind==='missing_from_snapshot')all.push(c);}
  }else throw Error('Unexpected inventory entry '+p);
 }
}
walk(resolve(root,base+'instruments'));
assert.equal(instruments.size,summary.instrument_count);
assert.deepEqual(counts,summary.candidate_counts);
assert.deepEqual(reconcileLedger(reports,all,total,true),ledger.result);
console.log(JSON.stringify({source_classifications:classifications,source_files:sourceCache.size,operation_evidence:test.operation_evidence_passed,negative_controls:checked.negative_controls.length+operationMutationChecks.length+replay.negative_controls.length,positive_controls:replay.positive_controls,baseline_reports:instruments.size,baseline_identity_multiplicity:baselineDiagnostics(all),ledger:ledger.result,scope:'Exact-byte historical reference review; no current-law target validation or legal determination'},null,2));
