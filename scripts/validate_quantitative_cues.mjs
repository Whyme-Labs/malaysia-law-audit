import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {execFileSync} from 'node:child_process';
import {extractQuantities,signature,verifySpans,selfTest} from '../quantitative_cues.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const json=p=>JSON.parse(read(p).toString('utf8'));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
assert.equal(process.argv.length,3,'Usage: node scripts/validate_quantitative_cues.mjs CORPUS');
const corpus=realpathSync(process.argv[2]),cache=new Map();
const dev=json('formal/quantitative-development.json'),challenge=json('formal/quantitative-challenge.json');
const devReport=json('formal/quantitative-development-report.json'),challengeReport=json('formal/quantitative-challenge-report.json');
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),dev.revision);
assert.equal(dev.revision,challenge.revision);
assert.equal(blob(read('quantitative_cues.mjs')),challenge.parser_blob);
assert.equal(challenge.parser_blob,challengeReport.parser_blob);
assert.equal(challenge.freeze_commit,challengeReport.freeze_commit);
function replay(manifest){
  return manifest.cases.map(a=>{
    assert(!isAbsolute(a.path));const p=realpathSync(resolve(corpus,a.path)),rel=relative(corpus,p);
    assert(rel&&!isAbsolute(rel)&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\'));
    if(!cache.has(p)){const raw=readFileSync(p);cache.set(p,{sha:blob(raw),lines:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/)});}
    const f=cache.get(p);assert.equal(f.sha,a.blob,a.path);
    const line=f.lines[a.line-1];assert.equal(typeof line,'string');const r=extractQuantities(line,a);verifySpans(r,line);
    const actual=signature(r);
    return {path:a.path,line:a.line,expected:a.expected,actual,match:JSON.stringify(actual)===JSON.stringify(a.expected)};
  });
}
function basic(results){return {anchors:results.length,matched:results.filter(x=>x.match).length,candidates:results.filter(x=>x.actual.status==='candidate').length,deferred:results.filter(x=>x.actual.status==='deferred').length};}
const a=replay(dev),b=replay(challenge);
assert.deepEqual(selfTest(),devReport.tests);
assert.deepEqual(a,devReport.results);assert.deepEqual(b,challengeReport.results);
assert.deepEqual(basic(a),devReport.totals);
const totals={...basic(b),tp:b.filter(x=>x.actual.status==='candidate'&&x.expected.status==='candidate').length,fp:b.filter(x=>x.actual.status==='candidate'&&x.expected.status!=='candidate').length,fn:b.filter(x=>x.actual.status!=='candidate'&&x.expected.status==='candidate').length,wrong_candidate_signatures:b.filter(x=>x.actual.status==='candidate'&&x.expected.status==='candidate'&&!x.match).length};
assert.deepEqual(totals,challengeReport.totals);
console.log(JSON.stringify({synthetic:selfTest().length,development:basic(a),challenge:totals,exact_source_files:cache.size,scope:'Source-grounded quantitative candidates only; no legal interpretation claim'},null,2));
