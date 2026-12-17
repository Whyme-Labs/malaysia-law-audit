// Replay v0.27 against pinned baseline reports and local source bytes.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {buildFinanceIndex,resolveFinance,selfTest as parserTests} from '../finance_scope.mjs';
import {reconcileFinance,selfTestReview} from '../finance_scope_review.mjs';
import {auditLists,generateLean,selfTest as listTests} from '../finance_commencement.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const hash256=b=>createHash('sha256').update(b).digest('hex');
const files={
 'finance_scope.mjs':'2e8d9dc48d4d0a70af5c789f8b12f595cf727f8f',
 'finance_scope_review.mjs':'6b4aa5558c5b0cb074b88d285ad3bd7dbd0ec0d8',
 'finance_commencement.mjs':'1bd90fdde31f739971a827ea020f172e2cd2f443',
 'formal/finance-chapter-manifest.json':'048f767d5349d506f8a67d5fb1d6191eff70f0f6',
 'formal/finance-target-index.json':'db7b927c78e52862e5dfdad1f7172f80b336e018',
 'formal/finance-reference-report.json':'95e626bc93013bfa9cfd5ee20a709618991e8fe8',
 'formal/finance-reference-test-report.json':'6dd74c9934e3af3c4f1006c347c4299b01125689',
 'formal/finance-commencement-report.json':'3c95f8bac77397f66fdd67a15157897a1dc0322a',
 'formal/Finance293Commencement.lean':'3dc30286e03c66210861123c9559ab7298835b8f'
};
for(const [p,sha] of Object.entries(files))assert.equal(blob(read(p)),sha,p);
const manifest=json('formal/finance-chapter-manifest.json'),index=json('formal/finance-target-index.json');
const report=json('formal/finance-reference-report.json'),test=json('formal/finance-reference-test-report.json');
const commencement=json('formal/finance-commencement-report.json');
assert.equal(manifest.revision,report.revision);
assert.equal(index.revision,report.revision);
assert.equal(commencement.revision,report.revision);
assert.equal(manifest.parser_blob,files['finance_scope.mjs']);
assert.equal(report.parser_blob,files['finance_scope.mjs']);
assert.equal(report.chapter_manifest_blob,files['formal/finance-chapter-manifest.json']);
assert.equal(report.target_index_blob,files['formal/finance-target-index.json']);
assert.equal(test.report_blob,files['formal/finance-reference-report.json']);
assert.equal(test.core_blob,files['finance_scope_review.mjs']);
assert.equal(commencement.code_blob,files['finance_commencement.mjs']);
assert.equal(commencement.lean_blob,files['formal/Finance293Commencement.lean']);
assert.equal(parserTests(),13);
assert.equal(process.argv.length,3,'Usage: node scripts/validate_finance_scope.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
const git=(...args)=>execFileSync('git',['-C',corpus,...args],{encoding:'utf8',maxBuffer:32*1024*1024});
assert.equal(git('rev-parse','HEAD').trim(),report.revision);
assert.equal(git('status','--porcelain').trim(),'');
const cache=new Map();
function source(path,sha){
  assert(!isAbsolute(path));
  const p=realpathSync(resolve(corpus,path)),rel=relative(corpus,p);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  if(!cache.has(p))cache.set(p,readFileSync(p));
  const raw=cache.get(p);assert.equal(blob(raw),sha,path);
  return {raw,text:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw)};
}
for(const r of index.records){
  assert.equal(git('rev-parse','HEAD:'+r.folder).trim(),r.tree);
  const rows=git('ls-tree','-z','HEAD:'+r.folder).split('\0').filter(Boolean).map(x=>{
    const m=/^(\d+) (\w+) ([0-9a-f]{40})\t(.*)$/s.exec(x);assert(m);return {type:m[2],name:m[4],blob:m[3]};
  });
  const observed=rows.filter(x=>x.type==='blob'&&/^(?:s|sec)-\d+-?[a-z]*\.md$/i.test(x.name)).map(({name,blob})=>({name,blob})).sort((a,b)=>a.name.localeCompare(b.name));
  assert.deepEqual(observed,r.files);
  assert.equal(rows.find(x=>x.name==='README.md')?.blob,r.readme_blob);
  assert.equal(source(r.folder+'/README.md',r.readme_blob).text.split(/\r?\n/)[0],r.heading);
}
const baselineDir='results/2026-12-09-e2e0370cae38-v06-v07/structural/instruments/';
const all=[],results=[],pins=new Map(report.results.map(r=>[r.anchor.source,r.anchor.source_blob]));
for(const r of manifest.records){
  const readme=source(r.folder+'/README.md',r.readme_blob).text;
  const decls=r.decls.map(d=>({...d,text:source(r.folder+'/'+d.file,d.blob).text}));
  const chapterIndex=buildFinanceIndex(readme,decls);assert.deepEqual(chapterIndex,r.index);
  const raw=read(baselineDir+r.folder+'.json');assert.equal(blob(raw),r.baseline_blob);
  const baseline=JSON.parse(raw);
  for(const c of baseline.candidates){
    assert.equal(c.kind,'missing_from_snapshot');
    const source_blob=pins.get(c.source);assert(source_blob,c.source);
    const s=source(c.source,source_blob);assert.equal(hash256(s.raw),c.source_sha256);
    const anchor={...c,source_blob};
    all.push(c);results.push({anchor,result:resolveFinance(s.text,anchor,chapterIndex,index)});
  }
}
assert.equal(pins.size,report.source_files);
assert.deepEqual(results,report.results);
for(const h of report.next_headings)assert.equal(source(h.path,h.blob).text.split(/\r?\n/)[0],h.heading);
for(const e of report.target_states){
  const ls=source(e.path,e.blob).text.split(/\r?\n/),body=ls.filter(l=>l.trim()&&!l.startsWith('#')).join(' ');
  const state=!body.trim()?'empty':/^\s*\d+[a-z]*\.\s*\((?:deleted|repealed|omitted|revoked)\b/i.test(body)?'inactive_marker':'body_present';
  assert.equal(ls[0],e.heading);assert.equal(state,e.state);
}
const checked=selfTestReview(report,all);assert.deepEqual(checked.result,test.result);assert.deepEqual(checked.negative_controls,test.negative_controls);
assert.deepEqual(reconcileFinance(report,all),report.totals);
const s=source(commencement.source.path,commencement.source.blob).text;
for(const p of commencement.supporting_sources)source(p.path,p.blob);
assert.deepEqual(auditLists(s),commencement.observed);
assert.deepEqual(auditLists(s.replace('21 and 2 shall','21 and 22 shall')),commencement.hypothetical_repair);
assert.equal(listTests(s),commencement.synthetic_assertions);
assert.equal(generateLean(auditLists(s)),read('formal/Finance293Commencement.lean').toString('utf8'));
assert.equal(commencement.lean_kernel,'not_executed');
console.log(JSON.stringify({parser_assertions:13,review_negative_controls:checked.negative_controls.length,commencement_assertions:commencement.synthetic_assertions,finance_review:checked.result,commencement:{uncovered:commencement.observed.uncovered,unexpected:commencement.observed.unexpected,lean_source_reproduced:true,kernel:'separate gate'},scope:'Frozen corpus metadata and literal set checks only; no current-law or legal validity determination'},null,2));
