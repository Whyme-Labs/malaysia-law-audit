#!/usr/bin/env python3
"""Full-checkout structural screening. Findings are corpus review leads, not legal errors.
Export paths, line numbers and hashes, not copies of source provisions.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, tempfile, unittest
from collections import Counter, defaultdict
from pathlib import Path
from amendment_audit import parse_file, explicit_gaps, OWN_TOMBSTONE, extract_date
from reference_context import embedded_context

REF = re.compile(r'\b(?P<kind>articles?|sections?)\s+(?P<ids>\d+[a-z]*(?:\s*(?:,\s*|,?\s+(?:and|or)\s+)\d+[a-z]*)*)\b', re.I)
EXTERNAL = re.compile(r'^\s*(?:\([^)]*\)\s*)*of\s+(?!this\s+(?:Act|Constitution)\b)', re.I)
INTERNAL = re.compile(r'^\s*(?:\([^)]*\)\s*)*of\s+this\s+(?:Act|Constitution)\b', re.I)
ID = re.compile(r'\d+[a-z]*', re.I)

def read_record(p,root):
    raw=p.read_bytes()
    text=raw.decode('utf-8-sig')
    # Source headers are editorial metadata, not operative provisions.
    lines=text.splitlines()
    start=1 if lines and lines[0].startswith('#') else 0
    body='\n'.join(lines[start:]).strip()
    state='empty' if not body else 'tombstone' if OWN_TOMBSTONE.match(body) else 'present'
    return {'path':p.relative_to(root).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'status':state,'lines':lines[start:],'start':start}

def screen_folder(folder,root):
    index=defaultdict(list); declared=set(); pages=0; decode_failures=[]
    article=folder.name=='constitution'
    for p in sorted(folder.glob('*.md')):
        if p.name.startswith('page-'): pages+=1
        key=parse_file(p.name)
        if key is None: continue
        if article!=(p.name.lower().startswith('art-')): continue
        try:r=read_record(p,root)
        except UnicodeError:
            decode_failures.append(p.relative_to(root).as_posix());continue
        index[key].append(r);declared.update(explicit_gaps('\n'.join(r['lines'])))
    rd=folder/'README.md'
    date=extract_date(rd.read_text(encoding='utf-8-sig',errors='replace')) if rd.exists() else None
    stats=Counter(); candidates=[]; deferred=[]
    for ident,records in index.items():
        if len(records)>1:
            candidates.append({'kind':'duplicate_identifier','target':ident,'paths':[r['path'] for r in records]})
        for r in records:
            if r['status']!='present':continue
            contexts=embedded_context(r['lines'])
            for offset,line in enumerate(r['lines']):
                n=offset+r['start']+1
                context=contexts.get(offset)
                for m in REF.finditer(line):
                    if m['kind'].lower().startswith('article')!=article:continue
                    after=line[m.end():]
                    scope='explicit_internal' if INTERNAL.match(after) else 'external_or_uncertain' if EXTERNAL.match(after) else 'unqualified'
                    for tok in ID.findall(m['ids']):
                        target=tok.upper(); entries=index.get(target,[])
                        if scope=='external_or_uncertain': status='external_or_uncertain'
                        elif context:
                            status='embedded_context_unresolved'
                            deferred.append({'kind':status,'scope':scope,'context':context,'source':r['path'],'line':n,'source_sha256':r['sha256'],'target':target})
                        elif len(entries)>1: status='ambiguous_target'
                        elif len(entries)==1:status='resolved' if entries[0]['status']=='present' else 'inactive_or_empty_target'
                        elif target.isdigit() and int(target) in declared:status='declared_inactive_slot'
                        else:status='missing_from_snapshot'
                        stats[status]+=1
                        if status in {'missing_from_snapshot','ambiguous_target','inactive_or_empty_target'}:
                            candidates.append({'kind':status,'scope':scope,'source':r['path'],'line':n,'source_sha256':r['sha256'],'target':target,'target_paths':[x['path'] for x in entries]})
    return {'instrument':folder.relative_to(root).as_posix(),'snapshot_date':date,'coverage':'provision_files' if index else 'page_only_unparsed' if pages else 'no_supported_files','provision_files':sum(map(len,index.values())),'page_files':pages,'decode_failures':decode_failures,'references':dict(stats),'candidates':candidates,'deferred_context':deferred}

def run(root,out):
    root=root.resolve();out=out.resolve()
    if root==out or root in out.parents:raise ValueError('output must be outside corpus')
    if not (root/'acts').is_dir() or not (root/'constitution').is_dir():raise ValueError('invalid corpus layout')
    folders=[root/'constitution']+[f for f in sorted((root/'acts').glob('*/*')) if f.is_dir() and re.match(r'^\d+-',f.name)]
    revision=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    if out.exists():raise FileExistsError(f'output directory already exists: {out}')
    out.mkdir(parents=True)
    counts=Counter();coverage=Counter();kinds=Counter();review=[];deferred_review=[];provisions=0;page_files=0;errors=0
    for f in folders:
        r=screen_folder(f,root);coverage[r['coverage']]+=1;counts.update(r['references']);provisions+=r['provision_files'];page_files+=r['page_files'];errors+=len(r['decode_failures'])
        kinds.update(c['kind'] for c in r['candidates']);review.extend(c for c in r['candidates'] if c.get('scope')=='explicit_internal')
        deferred_review.extend(c for c in r['deferred_context'] if c['scope']=='explicit_internal')
        p=out/'instruments'/Path(r['instrument']).with_suffix('.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
    summary={'revision':revision,'scope':'Federal Constitution and principal Acts; snapshot only; no subsidiary legislation, paragraph-level resolution, or legal validity conclusions','instrument_count':len(folders),'coverage':dict(coverage),'provision_files':provisions,'page_files':page_files,'decode_failures':errors,'reference_counts':dict(counts),'candidate_counts':dict(kinds),'explicit_internal_candidate_count':len(review),'first_100_explicit_internal_candidates':review[:100],'deferred_context_reference_count':counts['embedded_context_unresolved'],'deferred_explicit_internal_count':len(deferred_review),'first_100_deferred_explicit_internal':deferred_review[:100]}
    (out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n');return summary

class Tests(unittest.TestCase):
    def test_screen(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);f=root/'acts'/'2000'/'1-demo';f.mkdir(parents=True)
            (f/'sec-001.md').write_text('# Section 1\n1. See sections 2 and 3; section 9 of another Act; section 8 of this Act; section 4; section 5.\n')
            (f/'s-002.md').write_text('# Section 2\n2. Text.\n3. (Deleted).\n')
            (f/'s-004.md').write_text('# Section 4\n4. (Deleted).\n')
            (f/'s-005.md').write_text('# Section 5\n5. Text.\n')
            (f/'sec-005.md').write_text('# Section 5\n5. Text.\n')
            r=screen_folder(f,root)
            self.assertEqual(r['references'],{'resolved':1,'declared_inactive_slot':1,'external_or_uncertain':1,'missing_from_snapshot':1,'inactive_or_empty_target':1,'ambiguous_target':1})
            self.assertEqual(len(r['candidates']),4)
            self.assertTrue(any(c.get('scope')=='explicit_internal' and c['target']=='8' for c in r['candidates']))
            self.assertNotIn('See sections',json.dumps(r))
    def test_page_only(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t);(f/'page-011.md').write_text('Page text.');self.assertEqual(screen_folder(f,f)['coverage'],'page_only_unparsed')
    def test_article(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);f=root/'constitution';f.mkdir();(f/'art-001.md').write_text('Article 2; section 9.');(f/'art-002.md').write_text('Text.');self.assertEqual(screen_folder(f,root)['references'],{'resolved':1})
    def test_output_guard(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.assertRaises(ValueError,run,root,root/'results')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',nargs='?',type=Path);p.add_argument('--output',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:unittest.main(argv=['corpus_scan.py'],verbosity=2)
    elif not a.root or not a.output:p.error('supply corpus root and --output')
    else: print(json.dumps(run(a.root,a.output),indent=2))
