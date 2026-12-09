// Offline reproduction of the v0.13 experiments. Writes nothing to the corpus.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {reconstructList,bindSkeleton,compareFormulas,operatorMutations,selfTest} from '../boolean_lists.mjs';
import {decomposeProvision,selfTest as propositionTests} from '../proposition_tree_v13.mjs';
import {selfTestCase} from '../clause_tree_case.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const pin='e2e0370cae38ddf8a944581bbabdbce4c56377a6';
const files={
 'boolean_lists.mjs':'2b76aee935c3e6e7a088f52d0a4e6169d8792c1c',
 'proposition_tree_v13.mjs':'62e6af8607ede27c26b84428ee06b6a9edc6f776',
 'clause_tree_case.mjs':'1b94015aad95306094c9023f481f7166c7e4d53e',
 'rule_cues.mjs':'bbb1c496cee36aedbdc8feeb812ffe9b0196ca5b'
};
for(const [p,sha] of Object.entries(files))assert.equal(blob(read(p)),sha,p);
assert.equal(selfTest(),18);assert.equal(propositionTests(),20);assert.equal(selfTestCase(),16);
assert.equal(process.argv.length,3,'Usage: node scripts/validate_boolean_lists.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),pin);
const cache=new Map();
function source(c){
  assert(!isAbsolute(c.path));
  const path=realpathSync(resolve(corpus,c.path)),rel=relative(corpus,path);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  if(!cache.has(path))cache.set(path,readFileSync(path));
  const raw=cache.get(path);assert.equal(blob(raw),c.sha,c.path);
  return new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
}
const manifestPath='formal/boolean-list-manifest.json';
const m=json(manifestPath),report=json('formal/boolean-list-report.json');
assert.equal(m.revision,pin);assert.equal(report.revision,pin);
assert.equal(m.parser_blob,files['boolean_lists.mjs']);assert.equal(report.parser_blob,m.parser_blob);
assert.equal(m.hierarchy_blob,files['clause_tree_case.mjs']);
assert.equal(report.integrated_proposition_blob,files['proposition_tree_v13.mjs']);
assert.equal(report.manifest_blob,blob(read(manifestPath)));
const results=[];
for(const c of m.cases){
  const r=reconstructList(source(c),c.anchor);
  const group_match=r.status==='review_required'&&JSON.stringify(r.groups.map(({line,operator})=>({line,operator})))===JSON.stringify(c.expected_groups);
  const omitted_match=r.status==='review_required'&&JSON.stringify(r.omitted.map(x=>x.line))===JSON.stringify(c.expected_omitted||[]);
  assert(group_match&&omitted_match,c.id);
  assert.equal(r.ir_eligible,false);
  const row={id:c.id,status:r.status,group_match,omitted_match,groups:r.groups,omitted:r.omitted,skeleton:r.skeleton};
  if(!c.structural_only){
    const bound=bindSkeleton(r,c.qualifiers),comparison=compareFormulas(bound.formula,c.expected);
    assert.equal(bound.ir_eligible,false);
    assert.equal(comparison.disagreements,0,c.id);
    const mutations=operatorMutations(bound.formula).map(x=>({path:x.path,before:x.before,after:x.after,...compareFormulas(x.formula,c.expected)}));
    assert(mutations.every(x=>x.disagreements>0),c.id+' mutation');
    Object.assign(row,{bound,comparison,mutations});
  }
  results.push(row);
}
assert.deepEqual(results,report.results);
const totals={cases:results.length,group_matches:results.filter(r=>r.group_match&&r.omitted_match).length,formula_cases:results.filter(r=>r.comparison).length,worlds:results.reduce((a,r)=>a+(r.comparison?.worlds||0),0),disagreements:results.reduce((a,r)=>a+(r.comparison?.disagreements||0),0),mutations:results.reduce((a,r)=>a+(r.mutations?.length||0),0),detected:results.reduce((a,r)=>a+(r.mutations?.filter(x=>x.disagreements>0).length||0),0),mutation_worlds:results.reduce((a,r)=>a+(r.mutations?.reduce((n,x)=>n+x.worlds,0)||0),0)};
assert.deepEqual(totals,report.totals);
const p=decomposeProvision(source(m.cases[0]));
const checks=[7,8,11,12].map(line=>{
  const q=p.propositions.find(p=>p.line===line),n=p.nodes.find(x=>x.id===q.node);
  const chain=[n];while(chain[0].parent!==null)chain.unshift(p.nodes.find(x=>x.id===chain[0].parent));
  return {line,chain:chain.map(x=>x.kind+':'+x.label),inherited:q.lead_in_candidate_lines,eligible:q.ir_eligible};
});
assert.deepEqual(checks,report.integrated_hierarchy_checks);
assert(checks.every(c=>!c.eligible));
const challengePath='formal/boolean-list-challenge.json',cm=json(challengePath),cr=json('formal/boolean-list-challenge-report.json');
assert.equal(cm.revision,pin);assert.equal(cr.revision,pin);
assert.equal(cm.parser_blob,files['boolean_lists.mjs']);assert.equal(cr.parser_blob,cm.parser_blob);
assert.equal(cr.manifest_blob,blob(read(challengePath)));
const challenge=cm.cases.map(c=>{
  const r=reconstructList(source(c),c.anchor);
  const actual=r.status==='review_required'?{status:r.status,groups:r.groups.map(({line,operator})=>({line,operator}))}:{status:r.status,reason:r.reason};
  return {id:c.id,expected:c.expected,actual,match:JSON.stringify(actual)===JSON.stringify(c.expected),ir_eligible:r.ir_eligible};
});
assert.deepEqual(challenge,cr.results);assert(challenge.every(x=>x.match&&!x.ir_eligible));
const ct={cases:challenge.length,matches:challenge.filter(x=>x.match).length,reconstructed:challenge.filter(x=>x.actual.status==='review_required').length,deferred:challenge.filter(x=>x.actual.status==='deferred').length};
assert.deepEqual(ct,cr.totals);
console.log(JSON.stringify({revision:pin,synthetic_assertions:{boolean:18,propositions:20,hierarchy:16},totals,challenge:ct,integrated_hierarchy_checks:checks.length,scope:'Conditional grouping and Boolean equivalence only; not legal validity, automatic semantic translation, or Lean verification'},null,2));
