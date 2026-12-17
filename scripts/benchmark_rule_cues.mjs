import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync, realpathSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve, relative, isAbsolute, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {evaluate} from '../rule_cues.mjs';

const blob = raw => createHash('sha1').update(`blob ${raw.length}\0`).update(raw).digest('hex');
const within = (root, path) => {
  const rel = relative(root, path);
  return rel === '' || (!isAbsolute(rel) && rel !== '..' && !rel.startsWith('../') && !rel.startsWith('..\\'));
};
const [corpusArg, manifestPath, outputArg] = process.argv.slice(2);
if (process.argv.length !== 5) throw Error('Usage: node scripts/benchmark_rule_cues.mjs CORPUS MANIFEST OUTPUT');
const corpus = realpathSync(corpusArg);
const output = resolve(realpathSync(dirname(resolve(outputArg))), outputArg.split(/[\\/]/).at(-1));
if (within(corpus, output)) throw Error('Output must be outside corpus');
const rawManifest = readFileSync(manifestPath);
const manifest = JSON.parse(rawManifest.toString('utf8'));
const revision = execFileSync('git', ['-C', corpus, 'rev-parse', 'HEAD'], {encoding:'utf8'}).trim();
if (revision !== manifest.revision) throw Error('Wrong corpus revision');
const classifier_blob = blob(readFileSync(fileURLToPath(new URL('../rule_cues.mjs', import.meta.url))));
if (manifest.frozen_classifier_blob && manifest.frozen_classifier_blob !== classifier_blob) throw Error('Challenge classifier hash mismatch');
const cases = manifest.cases.map(c => {
  if (isAbsolute(c.path)) throw Error('Absolute source path');
  const path = realpathSync(resolve(corpus, c.path));
  if (!within(corpus, path)) throw Error('Source outside corpus');
  const raw = readFileSync(path);
  if (blob(raw) !== c.sha) throw Error('Source mismatch: '+c.path);
  return {...c, text:new TextDecoder('utf-8', {fatal:true, ignoreBOM:true}).decode(raw)};
});
const report = {revision, classifier_blob, manifest_blob:blob(rawManifest), sources:manifest.cases.map(({path,sha})=>({path,sha})), ...evaluate(cases)};
writeFileSync(output, JSON.stringify(report,null,2)+'\n', {encoding:'utf8', flag:'wx'});
console.log(`Saved metadata-only report: ${output}`);
