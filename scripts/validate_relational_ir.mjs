// Reproduce the finite relational model benchmark from committed artifacts.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {validateModel} from '../relational_ir.mjs';
import {benchmark} from '../relational_benchmark.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const modelPath='formal/relational-model.json',model=json(modelPath);
const report=json('formal/relational-report.json'),provenance=json('formal/relational-provenance.json');
const files={'relational_ir.mjs':'d3ad8272bb76f6dce773a514c901fc85f10e2944','relational_benchmark.mjs':'0abde3bfa226e6a43379e6f84d2adbe73f984230',[modelPath]:'9358f2ed787ce01c993f2c51a231201736604cc9'};
for(const [path,sha] of Object.entries(files))assert.equal(blob(read(path)),sha,path);
assert.equal(report.engine_blob,files['relational_ir.mjs']);
assert.equal(report.model_blob,files[modelPath]);
assert.equal(provenance.model_blob,files[modelPath]);
assert.equal(provenance.revision,model.corpus_revision);
validateModel(model);
const {engine_blob,model_blob,...expected}=report;
const actual=benchmark(model);
assert.deepEqual(actual,expected);
assert.equal(actual.tests.length,28);
assert.equal(actual.totals.baseline_disagreements,0);
assert.equal(actual.totals.mutations_detected,3);
assert.equal(actual.totals.mutation_disagreements,20);

let sources='not_requested';
if(process.argv.length===3){
  const corpus=realpathSync(process.argv[2]);
  assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),model.corpus_revision);
  const cache=new Map();
  const anchors=model.sources.map(s=>{
    assert(!isAbsolute(s.path));
    const path=realpathSync(resolve(corpus,s.path)),rel=relative(corpus,path);
    assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
    if(!cache.has(path))cache.set(path,readFileSync(path));
    const raw=cache.get(path);
    const hash_matches=blob(raw)===s.blob;
    const lines=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/);
    const range_present=s.lines[0]>=1&&s.lines[1]<=lines.length&&lines.slice(s.lines[0]-1,s.lines[1]).every(x=>x.trim().length>0);
    return {id:s.id,path:s.path,blob:s.blob,lines:s.lines,hash_matches,range_present};
  });
  assert.deepEqual(anchors,provenance.anchors);
  assert(anchors.every(x=>x.hash_matches&&x.range_present));
  assert.equal(cache.size,provenance.files);
  sources='exact_checkout_bytes_verified';
}else assert.equal(process.argv.length,2,'Usage: node scripts/validate_relational_ir.mjs [CORPUS]');
console.log(JSON.stringify({tests:actual.tests.length,totals:actual.totals,sources,scope:'Finite simulation and source verification only; not independently validated legal semantics or Lean compilation'},null,2));
