import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {parseProvisionCase,selfTestCase} from '../clause_tree_case.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const expected=JSON.parse(read('formal/case-hierarchy-report.json').toString('utf8'));
assert.equal(selfTestCase(),16);
assert.equal(blob(read('clause_tree_case.mjs')),expected.parser_blob);
if(process.argv.length===2){
  console.log('16 synthetic case-sensitive hierarchy assertions passed; source checks not requested');
}else{
  assert.equal(process.argv.length,3,'Usage: node scripts/validate_case_hierarchy.mjs [CORPUS]');
  const corpus=realpathSync(process.argv[2]);
  assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),expected.revision);
  assert(!isAbsolute(expected.source.path));
  const path=realpathSync(resolve(corpus,expected.source.path)),rel=relative(corpus,path);
  assert(rel&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\')&&!isAbsolute(rel));
  const raw=readFileSync(path);assert.equal(blob(raw),expected.source.sha);
  const p=parseProvisionCase(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw));
  const checks=expected.checks.map(h=>{
    const row=p.rows.find(r=>r.line===h.line);assert(row);
    const actual=[...row.ancestors,row.node].map(id=>{const n=p.nodes.find(n=>n.id===id);return n.kind+':'+n.label});
    return {path:h.path,line:h.line,expected:h.expected,actual,match:JSON.stringify(actual)===JSON.stringify(h.expected)};
  });
  assert.deepEqual(checks,expected.checks);assert(checks.every(c=>c.match));
  assert.deepEqual(p.issues,expected.issues);
  assert(p.rows.every(r=>!r.ir_eligible));
  console.log(JSON.stringify({synthetic_assertions:16,source_checks:checks.length,issues:p.issues.length,scope:'Regression on known failing paths; not an independent semantic accuracy estimate'},null,2));
}
