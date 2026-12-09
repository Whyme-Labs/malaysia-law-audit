import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {execFileSync} from 'node:child_process';
import {benchmark} from '../temporal_audit.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
assert.equal(process.argv.length,3,'Usage: node scripts/validate_temporal_audit.mjs CORPUS');
const plan=json('formal/temporal-audit-plan.json'),report=json('formal/temporal-audit-report.json'),corpus=realpathSync(process.argv[2]),files=Object.create(null);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),plan.revision);
for(const [path,sha] of Object.entries(plan.module_blobs))assert.equal(blob(read(path)),sha,path);
for(const s of plan.sources){
  assert(!isAbsolute(s.path));const p=realpathSync(resolve(corpus,s.path)),rel=relative(corpus,p);
  assert(rel&&!isAbsolute(rel)&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\'));
  if(!files[s.path]){const raw=readFileSync(p);files[s.path]={sha:blob(raw),lines:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/)};}
  assert.equal(files[s.path].sha,s.blob,s.path);
}
const actual=benchmark(plan,files);assert.deepEqual(actual,report);
console.log(JSON.stringify({verification:actual.verification,tests:actual.tests.length,totals:actual.totals,packets:actual.review_packets.map(x=>({id:x.id,classification:x.classification}))},null,2));
