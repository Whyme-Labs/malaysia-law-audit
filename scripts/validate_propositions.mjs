// Reproduce frozen v0.12 proposition benchmark without writing to the corpus.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {decomposeProvision,evaluatePropositions,selfTest} from '../proposition_tree.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=raw=>createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');
const pin='e2e0370cae38ddf8a944581bbabdbce4c56377a6';
const frozen='4aca9d342bd1c7265307edeb79efad43cb66d084';
assert.equal(process.argv.length,3,'Usage: node scripts/validate_propositions.mjs CORPUS');
const corpus=realpathSync(process.argv[2]);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),pin);
assert.equal(blob(read('proposition_tree.mjs')),frozen);
assert.equal(blob(read('clause_tree.mjs')),'6ff9363be49ef7daa5fcf3b208fb9c215ebbc63f');
assert.equal(blob(read('rule_cues.mjs')),'bbb1c496cee36aedbdc8feeb812ffe9b0196ca5b');
const readSource=c=>{
  assert(!isAbsolute(c.path));
  const path=realpathSync(resolve(corpus,c.path)),rel=relative(corpus,path);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  const raw=readFileSync(path);
  assert.equal(blob(raw),c.sha,c.path);
  const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
  const parsed=decomposeProvision(text),lines=text.split(/\r?\n/);
  assert(parsed.supported,c.path);
  assert(parsed.propositions.every(x=>x.ir_eligible===false&&x.review_required===true));
  for(const row of parsed.rows){
    const line=lines[row.line-1];
    const spans=parsed.propositions.filter(x=>x.line===row.line);
    let end=0;
    for(const p of spans){
      assert(p.start>=end&&p.start<p.end&&p.end<=line.length,c.path+':'+p.line);
      assert(!line.slice(end,p.start).trim(),'Dropped source content');
      assert(!p.cue||p.cue.start>=p.start&&p.cue.end<=p.end);
      end=p.end;
    }
    assert(!line.slice(end).trim(),'Dropped trailing content');
  }
  return {...c,text};
};
const comparable=x=>({totals:x.totals,effect_counts:x.effect_counts,errors:x.errors,changes:x.changes,issues:x.issues});
const reg=json('formal/proposition-regression-report.json');
assert.equal(reg.revision,pin);assert.equal(reg.proposition_blob,frozen);
const manifests=['formal/rule-cue-initial.json','formal/rule-cue-challenge.json','formal/clause-tree-challenge.json'];
for(let i=0;i<manifests.length;i++){
  const m=json(manifests[i]),expected=reg.samples[i];
  assert.equal(m.revision,pin);assert.equal(blob(read(manifests[i])),expected.manifest_blob);
  assert.deepEqual(evaluatePropositions(m.cases.map(readSource)),comparable(expected));
}
const path='formal/proposition-challenge.json',m=json(path),expected=json('formal/proposition-challenge-report.json');
assert.equal(m.revision,pin);assert.equal(expected.proposition_blob,frozen);
assert.equal(m.frozen_proposition_blob,frozen);assert.equal(expected.manifest_blob,blob(read(path)));
const cases=m.cases.map(readSource);
assert.deepEqual(evaluatePropositions(cases),comparable(expected));
const hierarchy=m.hierarchy_checks.map(c=>{
  const p=decomposeProvision(cases.find(x=>x.path===c.path).text),r=p.rows.find(r=>r.line===c.line);
  const n=p.nodes.find(n=>n.id===p.propositions.find(q=>q.id===r.proposition_ids[0]).node);
  const chain=[n];while(chain[0].parent!==null)chain.unshift(p.nodes.find(x=>x.id===chain[0].parent));
  const actual=chain.map(x=>x.kind+':'+x.label);
  return {...c,actual,match:JSON.stringify(actual)===JSON.stringify(c.expected)};
});
assert.deepEqual(hierarchy,expected.hierarchy_checks);
assert.equal(selfTest(),20);
console.log(JSON.stringify({revision:pin,synthetic_assertions:20,regression_lines:reg.samples.reduce((n,x)=>n+x.totals.lines,0),challenge_lines:expected.totals.lines,challenge_exact:expected.totals.exact,known_hierarchy_failures:hierarchy.filter(x=>!x.match).length,scope:'Reproduction of a benchmark including known failures, not certification'},null,2));
