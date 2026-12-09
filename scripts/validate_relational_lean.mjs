// Run from any working directory. No compiler installation or network access.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {generate} from '../relational_lean.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const model=read('formal/relational-model.json');
assert.equal(blob(model),'9358f2ed787ce01c993f2c51a231201736604cc9');
assert.equal(blob(read('relational_ir.mjs')),'d3ad8272bb76f6dce773a514c901fc85f10e2944');
const {lean,report}=generate(JSON.parse(model.toString('utf8')));
assert.equal(lean,read('formal/RelationalGenerated.lean').toString('utf8'));
assert.deepEqual(report,JSON.parse(read('formal/relational-lean-report.json')));
assert.equal(report.counts.reference_disagreements,0);
assert.equal(report.counts.evaluator_disagreements,0);
assert.equal(report.counts.mutation_disagreements,20);
assert.equal(report.counts.mutation_witnesses,5);
assert.equal(report.counts.claim_formulas,27);
assert.equal(report.counts.claim_comparisons,408);
const args=process.argv.slice(2);
if(args.length===0){
  console.log(JSON.stringify({counts:report.counts,kernel:"not_requested"},null,2));
}else{
  assert(args.length===2&&args[0]==='--kernel','Usage: node scripts/validate_relational_lean.mjs [--kernel NEW_OUT_DIR]');
  const out=resolve(args[1]);mkdirSync(out);
  const path=resolve(out,'RelationalGenerated.lean');writeFileSync(path,lean);
  const exe=process.env.LEAN||'lean';
  const version=spawnSync(exe,['--version'],{encoding:'utf8'});
  if(version.error||version.status!==0){console.error('Lean compiler unavailable');process.exit(3);}
  writeFileSync(resolve(out,'lean-version.txt'),version.stdout);
  const run=spawnSync(exe,['-o',resolve(out,'RelationalGenerated.olean'),path],{cwd:out,encoding:'utf8',maxBuffer:8*1024*1024});
  writeFileSync(resolve(out,'kernel.log'),(run.stdout||'')+(run.stderr||''));
  if(run.error||run.status!==0){console.error(run.error||run.stderr||run.stdout);process.exit(1);}
  console.log(JSON.stringify({counts:report.counts,kernel:"passed"},null,2));
}
