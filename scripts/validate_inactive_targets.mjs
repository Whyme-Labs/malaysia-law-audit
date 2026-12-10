// Verify the entire frozen structural inventory and pinned source files.
// Does not determine legal effect. All review outcomes remain non-promoted.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {reconcile,selfTest} from '../inactive_target_review.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const sha=(algo,b)=>createHash(algo).update(b).digest('hex');
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const registerPath='formal/inactive-target-review.json',register=json(registerPath),expected=json('formal/inactive-target-review-test-report.json');
assert.equal(blob(read(registerPath)),expected.register_blob);
assert.equal(blob(read('inactive_target_review.mjs')),expected.core_blob);
assert.equal(register.baseline_commit,'cc9c6003edaab46ffa45c980b43f3d017c9fd74a');
assert.equal(register.baseline_path,'results/2026-12-09-e2e0370cae38-v06-v07/structural');
const summary=json(register.baseline_path+'/summary.json');
assert.equal(summary.revision,register.corpus_revision);
const inventory=[],inactive=[],counts={missing_from_snapshot:0,inactive_or_empty_target:0},instruments=new Set();
function walk(dir){
  for(const e of readdirSync(dir,{withFileTypes:true})){
    const path=resolve(dir,e.name);
    if(e.isDirectory())walk(path);
    else if(e.isFile()&&e.name.endsWith('.json')){
      const raw=readFileSync(path),r=JSON.parse(raw.toString('utf8'));
      assert(!instruments.has(r.instrument),'Duplicate instrument');instruments.add(r.instrument);
      const rel=relative(root,path).split('\\').join('/');
      inventory.push({path:rel,sha:blob(raw),count:r.candidates.length});
      for(const c of r.candidates){
        assert(Object.hasOwn(counts,c.kind),'Unexpected candidate kind '+c.kind);
        counts[c.kind]++;
        if(c.kind==='inactive_or_empty_target')inactive.push({...c,instrument:r.instrument});
      }
    }else throw Error('Unexpected inventory entry');
  }
}
walk(resolve(root,register.baseline_path,'instruments'));
assert.equal(inventory.length,summary.instrument_count);
assert.deepEqual(counts,summary.candidate_counts);
const observed={counts,inventory,inactive};
const checked=selfTest(register,{...observed,inventory:register.report_inventory.map(x=>inventory.find(y=>y.path===x.path))});
assert.deepEqual(checked.result,expected.result);
assert.deepEqual(checked.negative_controls,expected.negative_controls);
assert.deepEqual(reconcile(register,observed),expected.result);
assert.equal(process.argv.length,3,'Usage: node scripts/validate_inactive_targets.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),register.corpus_revision);
const cache=new Map();
function source(path,pin){
  assert(!isAbsolute(path));
  const p=realpathSync(resolve(corpus,path)),rel=relative(corpus,p);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel),'Path outside corpus');
  if(!cache.has(p))cache.set(p,readFileSync(p));
  const raw=cache.get(p);assert.equal(blob(raw),pin,path);
  return {raw,lines:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/)};
}
for(const c of register.cases){
  const s=source(c.source,c.source_blob);
  assert.equal(sha('sha256',s.raw),c.source_sha256,c.source);
  assert(s.lines[c.line-1]?.trim(),'Source anchor absent '+c.review_id);
  const t=source(c.target_paths[0],c.target_blob);
  const body=t.lines.filter(x=>x.trim()&&!x.startsWith('#')).join(' ');
  assert(/^\s*\d+[a-z]*\.\s*\((?:deleted|repealed|omitted|revoked)\b/i.test(body),'Expected inactive target '+c.review_id);
  for(const p of c.additional_pins)source(p.path,p.blob);
}
source(register.general_saving_reference.path,register.general_saving_reference.blob);
console.log(JSON.stringify({inventory_reports:inventory.length,...checked.result,negative_controls:checked.negative_controls.length,unique_source_files:cache.size,scope:'Exact-byte metadata and provenance checks; no legal conclusion or independent legal review'},null,2));
