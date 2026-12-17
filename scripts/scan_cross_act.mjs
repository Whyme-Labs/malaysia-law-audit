import {buildIndex,scanFile,benchmark} from '../cross_act_discovery.mjs';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync,realpathSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,relative,isAbsolute} from 'node:path';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const blob=b=>createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
const manifest=JSON.parse(read('formal/cross-act-discovery-manifest.json'));
const corpus=realpathSync(process.argv[2]),mode=process.argv[3]||'--benchmark';
assert.equal(execFileSync('git',['-C',corpus,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),manifest.revision);
assert.equal(execFileSync('git',['-C',corpus,'status','--porcelain'],{encoding:'utf8'}).trim(),'');
assert.equal(blob(read('quantitative_cues.mjs')),manifest.parser_blob);
function file(path){
  const p=realpathSync(resolve(corpus,path)),rel=relative(corpus,p);
  assert(rel&&!isAbsolute(rel)&&rel!=='..'&&!rel.startsWith('../')&&!rel.startsWith('..\\'));
  const raw=readFileSync(p);return {sha:blob(raw),lines:new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw).split(/\r?\n/)};
}
if(mode==='--benchmark'){
  for(const r of manifest.index){const f=file(r.folder+'/README.md');assert.equal(f.sha,r.readme_blob);assert.equal(f.lines[0],r.heading);}
  const files=Object.fromEntries(manifest.sources.map(s=>[s.path,file(s.path)]));
  const actual=benchmark(manifest,files);assert.deepEqual(actual,JSON.parse(read('formal/cross-act-discovery-report.json')));
  console.log(JSON.stringify({tests:actual.tests.length,totals:actual.totals},null,2));
}else{
  assert.equal(mode,'--scan');assert(process.argv[4],'Usage: node scripts/scan_cross_act.mjs CORPUS --scan NEW_OUTPUT_DIRECTORY');
  const out=resolve(process.argv[4]),rel=relative(corpus,out);
  assert(rel&&(isAbsolute(rel)||rel==='..'||rel.startsWith('../')||rel.startsWith('..\\')),'Output must be outside corpus');
  const records=[],readFailures=[];
  for(const year of readdirSync(resolve(corpus,'acts'),{withFileTypes:true}).filter(x=>x.isDirectory()&&/^\d{4}$/.test(x.name)).map(x=>x.name).sort()){
    for(const d of readdirSync(resolve(corpus,'acts',year),{withFileTypes:true}).filter(x=>x.isDirectory()&&/^\d+-/.test(x.name)).map(x=>x.name).sort()){
      const folder='acts/'+year+'/'+d,files=readdirSync(resolve(corpus,folder),{withFileTypes:true}).filter(x=>x.isFile()).map(x=>x.name).sort();
      let heading=null;try{heading=file(folder+'/README.md').lines[0];}catch{readFailures.push(folder+'/README.md');}
      records.push({folder,heading,files});
    }
  }
  const index=buildIndex(records),rows=[];let scanned=0;
  for(const r of records)for(const name of r.files.filter(n=>/^(?:s|sec)-\d+-?[a-z]*\.md$/i.test(n))){
    const path=r.folder+'/'+name;
    try{const f=file(path);rows.push(...scanFile(index,{path,blob:f.sha,lines:f.lines}));scanned++;}
    catch(e){readFailures.push(path);}
  }
  const summary={revision:manifest.revision,scope:'Principal Act section files only; leading notwithstanding/subject-to clauses; exact titles/section files; no semantic interpretation',instruments:records.length,unindexed_instruments:index.unindexed,files_scanned:scanned,read_failures:readFailures,candidates:rows.filter(r=>r.status==='candidate').length,deferred:rows.filter(r=>r.status==='deferred').length,rows};
  // Resolve output parent to prevent a symlink redirect into corpus.
  const parent=realpathSync(resolve(out,'..')),target=resolve(parent,out.split(/[\\/]/).at(-1)),r=relative(corpus,target);
  assert(r&&(isAbsolute(r)||r==='..'||r.startsWith('../')||r.startsWith('..\\')),'Output must remain outside corpus');
  mkdirSync(target);writeFileSync(resolve(target,'cross-act-review.json'),JSON.stringify(summary,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({...summary,rows:undefined},null,2));
  if(readFailures.length)process.exitCode=2;
}
