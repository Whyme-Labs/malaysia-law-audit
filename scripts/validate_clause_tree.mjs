// Read-only, exact-byte validation of the frozen clause-tree benchmark.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, realpathSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve, relative, isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseProvision, assess, selfTest} from '../clause_tree.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = path => readFileSync(resolve(root, path));
const json = path => JSON.parse(read(path).toString('utf8'));
const blob = raw => createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');
const pin = 'e2e0370cae38ddf8a944581bbabdbce4c56377a6';
const frozen = '6ff9363be49ef7daa5fcf3b208fb9c215ebbc63f';
const old = 'bbb1c496cee36aedbdc8feeb812ffe9b0196ca5b';
assert.equal(process.argv.length, 3, 'Usage: node scripts/validate_clause_tree.mjs CORPUS');
const corpus = realpathSync(process.argv[2]);
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),pin);
assert.equal(blob(read('clause_tree.mjs')),frozen);
assert.equal(blob(read('rule_cues.mjs')),old);
const readSource = c => {
  assert(!isAbsolute(c.path), 'Absolute source path');
  const path = realpathSync(resolve(corpus,c.path));
  const rel = relative(corpus,path);
  assert(rel && rel !== '..' && !rel.startsWith('../') && !rel.startsWith('..\\') && !isAbsolute(rel), 'Source outside corpus');
  const raw = readFileSync(path);
  assert.equal(blob(raw), c.sha, 'Source hash mismatch: '+c.path);
  return new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);
};
const pairs = [
  ['formal/rule-cue-initial.json','formal/clause-tree-initial-report.json'],
  ['formal/rule-cue-challenge.json','formal/clause-tree-regression-report.json'],
  ['formal/clause-tree-challenge.json','formal/clause-tree-challenge-report.json']
];
const results=[];
for (const [manifestPath,reportPath] of pairs) {
  const manifest=json(manifestPath), expected=json(reportPath);
  assert.equal(manifest.revision,pin);
  assert.equal(expected.revision,pin);
  assert.equal(expected.clause_tree_blob,frozen);
  assert.equal(expected.manifest_blob,blob(read(manifestPath)));
  if(manifest.frozen_clause_tree_blob) assert.equal(manifest.frozen_clause_tree_blob,frozen);
  const actual=assess(manifest.cases.map(c=>({...c,text:readSource(c)})));
  assert.deepEqual(actual,{totals:expected.totals,nodes:expected.nodes,structural_issues:expected.structural_issues,errors:expected.errors}, reportPath);
  results.push({report:reportPath,lines:actual.totals.lines,exact:actual.totals.exact});
}
const hierarchy=json('formal/clause-tree-hierarchy-report.json');
assert.equal(hierarchy.revision,pin);
assert.equal(hierarchy.clause_tree_blob,frozen);
for (const c of hierarchy.checks) {
  const p=parseProvision(readSource(c));
  const row=p.rows.find(r=>r.line===c.line);
  assert(row,'Missing hierarchy line');
  const actual=[...row.ancestors,row.node].map(id=>{
    const n=p.nodes.find(x=>x.id===id); return n.kind+':'+n.label;
  });
  assert.deepEqual(actual,c.expected,c.path+':'+c.line);
  assert.deepEqual(actual,c.actual);
  assert.equal(c.match,true);
}
assert.equal(selfTest(),14);
console.log(JSON.stringify({revision:pin,clause_tree_blob:frozen,synthetic_assertions:14,hierarchy_checks:hierarchy.checks.length,reproduced:results,scope:'Structural and cue classification checks only, not legal interpretation or Lean verification'},null,2));
