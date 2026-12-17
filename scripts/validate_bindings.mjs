// Exact-checkout reproduction of the restricted semantic extraction experiment.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {extractBinding,validateCandidate,signature,selfTest} from '../binding_candidates.mjs';
import {composeReviewModel,compareRuleCores} from '../binding_composer.mjs';
import {benchmark} from '../relational_benchmark.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const pin='e2e0370cae38ddf8a944581bbabdbce4c56377a6';
const files={
  'binding_candidates.mjs':'57d4c987281d0cc3d8c88cdda62c02c3aa3919c5',
  'binding_composer.mjs':'6f7195925a752d74062afc04b06d01f4216fec0d',
  'relational_ir.mjs':'d3ad8272bb76f6dce773a514c901fc85f10e2944',
  'relational_benchmark.mjs':'0abde3bfa226e6a43379e6f84d2adbe73f984230',
  'formal/relational-model.json':'9358f2ed787ce01c993f2c51a231201736604cc9',
  'formal/relational-report.json':'8bcff9474c1cc30c472bbf4ec1847f6dd2d1755a',
  'formal/binding-manifest.json':'23e7f6648d66591b3cfb5588752fc5eeec6950f0',
  'formal/binding-composition-plan.json':'6a4104bc1f570ed9fec8cf407ce7aea40526fe4e',
  'formal/binding-challenge.json':'a0e4efb711f8a3fa46b48d6e0b57a4094b376e02'
};
for(const [p,sha] of Object.entries(files))assert.equal(blob(read(p)),sha,p);
const tests=selfTest();assert.equal(tests.length,29);
assert.equal(process.argv.length,3,'Usage: node scripts/validate_bindings.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),pin);
const cache=new Map();
function source(c){
  assert(!isAbsolute(c.path));
  const path=realpathSync(resolve(corpus,c.path)),rel=relative(corpus,path);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  if(!cache.has(path))cache.set(path,readFileSync(path));
  const raw=cache.get(path);assert.equal(blob(raw),c.blob,c.path);
  const line=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/)[c.line-1];
  assert(line?.trim(),c.path+':'+c.line);
  return line;
}
const m=json('formal/binding-manifest.json'),report=json('formal/binding-report.json');
assert.equal(m.revision,pin);assert.equal(report.revision,pin);
assert.equal(m.parser_blob,files['binding_candidates.mjs']);assert.equal(report.parser_blob,m.parser_blob);
assert.equal(report.manifest_blob,files['formal/binding-manifest.json']);
const records=[],results=m.cases.map(c=>{
  const line=source(c),candidate=extractBinding(line,c);
  assert(validateCandidate(candidate,line));
  assert.equal(candidate.ir_eligible,false);
  const actual=signature(candidate);
  records.push({id:c.id,line,candidate});
  return {id:c.id,split:c.split,expected:c.expected,actual,match:JSON.stringify(actual)===JSON.stringify(c.expected),candidate};
});
assert.deepEqual(results,report.results);assert(results.every(r=>r.match));
const totals={cases:results.length,matches:results.filter(x=>x.match).length,candidates:results.filter(x=>x.actual.status==='candidate').length,deferred:results.filter(x=>x.actual.status==='deferred').length,events:results.reduce((n,x)=>n+(x.candidate.events?.length||0),0),unresolved_candidates:results.filter(x=>x.candidate.unresolved?.length).length};
assert.deepEqual(totals,report.totals);
assert.equal(tests.length,report.synthetic_assertions);
const cm=json('formal/binding-challenge.json'),cr=json('formal/binding-challenge-report.json');
assert.equal(cm.revision,pin);assert.equal(cr.revision,pin);
assert.equal(cm.parser_blob,files['binding_candidates.mjs']);assert.equal(cr.parser_blob,cm.parser_blob);
assert.equal(cr.manifest_blob,files['formal/binding-challenge.json']);
const challenge=cm.cases.map(c=>{
  const line=source(c),candidate=extractBinding(line,c);assert(validateCandidate(candidate,line));
  const actual=signature(candidate);return {id:c.id,expected:c.expected,actual,match:JSON.stringify(actual)===JSON.stringify(c.expected)};
});
assert.deepEqual(challenge,cr.results);assert(challenge.every(x=>x.match));
const ct={cases:challenge.length,matches:challenge.filter(x=>x.match).length,deferred:challenge.filter(x=>x.actual.status==='deferred').length};
assert.deepEqual(ct,cr.totals);
const model=json('formal/relational-model.json'),plan=json('formal/binding-composition-plan.json'),composedReport=json('formal/binding-composition-report.json');
assert.equal(plan.extractor_blob,files['binding_candidates.mjs']);
assert.equal(plan.reference_model_blob,files['formal/relational-model.json']);
assert.deepEqual(composedReport.blobs,{
 extractor:files['binding_candidates.mjs'],engine:files['relational_ir.mjs'],benchmark:files['relational_benchmark.mjs'],model:files['formal/relational-model.json'],plan:files['formal/binding-composition-plan.json'],composer:files['binding_composer.mjs'],manifest:files['formal/binding-manifest.json'],referenceReport:files['formal/relational-report.json']
});
assert.equal(composedReport.revision,pin);
const devRecords=records.filter(r=>m.cases.find(c=>c.id===r.id).split==='development');
const generated=composeReviewModel(model,plan,devRecords);
assert.equal(generated.ir_eligible,false);assert.equal(generated.review_required,true);
assert.deepEqual(generated.audit,composedReport.audit);
const core=compareRuleCores(model,generated.model);assert.deepEqual(core,composedReport.core_comparisons);assert(core.every(x=>x.exact));
const actualBenchmark=benchmark(generated.model),{engine_blob,model_blob,...expected}=json('formal/relational-report.json');
assert.deepEqual(actualBenchmark,expected);assert.equal(composedReport.exact_reference_benchmark,true);
assert.deepEqual(actualBenchmark.totals,composedReport.benchmark_totals);
assert.equal(actualBenchmark.tests.length,composedReport.benchmark_tests);
const clone=x=>JSON.parse(JSON.stringify(x)),mutations=[];
const mutate=(name,fn)=>{
  const p=clone(plan);fn(p);let reason=null;
  try{composeReviewModel(model,p,devRecords);}catch(e){reason=String(e.message||e);}
  assert(reason,'Mutation unexpectedly accepted: '+name);
  mutations.push({name,detected:true,reason});
};
mutate('missing dependency',p=>p.dependencies=p.dependencies.filter(d=>d.candidate!=='b:3'));
mutate('changed reference text',p=>p.dependencies[0].reference='under subsection (2)');
mutate('wrong variable sort',p=>p.rules[0].bindings['b:2']={c:'b',b:'c'});
mutate('collapsed source and destination',p=>p.rules[3].bindings['p:4'].d='c');
mutate('unreviewed external fact',p=>p.rules[0].external_predicates=[]);
mutate('missing coordination disclosure',p=>p.rules[4].omitted_events=[]);
mutate('wrong alias reference',p=>p.rules[4].aliases[0].reference='section 28');
mutate('wrong quantified witness',p=>p.rules[4].exception.variable='q2');
assert.deepEqual(mutations,composedReport.plan_mutations);
console.log(JSON.stringify({revision:pin,synthetic_assertions:tests.length,extraction:totals,coverage_probe:ct,composed_rule_cores:core.length,benchmark:actualBenchmark.totals,binding_mutations:mutations.length,scope:'Restricted source-grounded extraction and explicit composition; not independent legal validation'},null,2));
