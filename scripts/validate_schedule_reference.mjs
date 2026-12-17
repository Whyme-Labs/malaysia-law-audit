// Reproduce the Act 860 schedule cluster against an exact local corpus.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {parseSchedule,selfTest} from '../schedule_reference.mjs';
import {reconcile,selfTestReview} from '../schedule_reference_review.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const files={
 'schedule_reference.mjs':'82d0bb536b8aa91db753fd1cc251d8f9e3f50ca4',
 'schedule_reference_review.mjs':'043499751bbcf0533ff44bd67da79a28e6b182a1',
 'formal/schedule-target-index.json':'477901fba480680ca80b7b695a6b4f12112b0471',
 'formal/schedule-reference-report.json':'c8769af95a840f0018ae3e129c462f5b077138f0',
 'formal/schedule-reference-evidence.json':'72784b46d83ec0d7f791296b466dcfec05108d68',
 'formal/schedule-reference-test-report.json':'9af23f57230cb55ad28e609f4d2493296b4add1e'
};
for(const [p,sha] of Object.entries(files))assert.equal(blob(read(p)),sha,p);
const index=json('formal/schedule-target-index.json'),report=json('formal/schedule-reference-report.json');
const evidence=json('formal/schedule-reference-evidence.json'),test=json('formal/schedule-reference-test-report.json');
assert.equal(index.revision,report.revision);assert.equal(evidence.revision,report.revision);
assert.equal(report.parser_blob,files['schedule_reference.mjs']);
assert.equal(report.index_blob,files['formal/schedule-target-index.json']);
assert.equal(evidence.parser_report_blob,files['formal/schedule-reference-report.json']);
assert.equal(test.review_blob,files['schedule_reference_review.mjs']);
assert.equal(test.parser_report_blob,files['formal/schedule-reference-report.json']);
assert.equal(test.evidence_blob,files['formal/schedule-reference-evidence.json']);
assert.equal(selfTest(),report.tests);
assert.equal(process.argv.length,3,'Usage: node scripts/validate_schedule_reference.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
const git=(...args)=>execFileSync('git',['-C',corpus,...args],{encoding:'utf8'});
assert.equal(git('rev-parse','HEAD').trim(),report.revision);
assert.equal(git('status','--porcelain').trim(),'');
function local(path,sha){
  assert(!isAbsolute(path));
  const p=realpathSync(resolve(corpus,path)),rel=relative(corpus,p);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  const raw=readFileSync(p);assert.equal(blob(raw),sha,path);
  return raw;
}
const decode=raw=>new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
for(const r of index.records){
  assert.equal(git('rev-parse','HEAD:'+r.folder).trim(),r.tree);
  const rows=git('ls-tree','-z','HEAD:'+r.folder).split('\0').filter(Boolean).map(x=>{
    const m=/^(\d+) (\w+) ([0-9a-f]{40})\t(.*)$/s.exec(x);assert(m);return {type:m[2],name:m[4],blob:m[3]};
  });
  const observed=rows.filter(x=>x.type==='blob'&&/^(?:s|sec)-\d+-?[a-z]*\.md$/i.test(x.name)).map(({name,blob})=>({name,blob})).sort((a,b)=>a.name.localeCompare(b.name));
  assert.deepEqual(observed,r.files);
  assert.equal(rows.find(x=>x.name==='README.md')?.blob,r.readme_blob);
  assert.equal(decode(local(r.folder+'/README.md',r.readme_blob)).split(/\r?\n/)[0],'# '+r.title+' [Act '+r.number+']');
}
const baselineRaw=read(evidence.baseline_path);
assert.equal(blob(baselineRaw),report.baseline_report_blob);
const baseline=JSON.parse(baselineRaw);
assert.equal(baseline.candidates.length,43);
const raw=local(report.source.path,report.source.blob);
const sourceSha=createHash('sha256').update(raw).digest('hex'),source=decode(raw);
const actual=baseline.candidates.map(c=>{
  assert.equal(c.kind,'missing_from_snapshot');
  assert.equal(c.source,report.source.path);assert.equal(c.source_sha256,sourceSha);
  return {...parseSchedule(source,index,{...c,source_blob:report.source.blob}),baseline_source_sha256:c.source_sha256};
});
assert.deepEqual(actual,report.results);
const counts=Object.fromEntries([...new Set(actual.map(x=>x.status))].sort().map(s=>[s,actual.filter(x=>x.status===s).length]));
assert.deepEqual(counts,report.counts);
const expectedFiles=evidence.target_states;
const states=expectedFiles.map(x=>{
  const lines=decode(local(x.path,x.blob)).split(/\r?\n/),body=lines.filter(l=>l.trim()&&!l.startsWith('#')).join(' ');
  return {path:x.path,blob:x.blob,heading:lines[0],state:!body.trim()?'empty':/^\s*\d+[a-z]*\.\s*\((?:deleted|repealed|omitted|revoked)\b/i.test(body)?'inactive_marker':'body_present'};
});
assert.deepEqual(states,expectedFiles);
const tested=selfTestReview(report,evidence);
assert.deepEqual(tested.result,test.result);assert.deepEqual(tested.negative_controls,test.negative_controls);
assert.deepEqual(reconcile(report,evidence),test.result);
console.log(JSON.stringify({parser_tests:report.tests,review_negative_controls:tested.negative_controls.length,indexed_act_trees:index.records.length,indexed_section_files:index.records.reduce((n,r)=>n+r.files.length,0),...tested.result,scope:'Pinned schedule replay and recorded visual annotations only; no current legal conclusion'},null,2));
