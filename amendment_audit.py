#!/usr/bin/env python3
"""Conservative structural/temporal audit. Never treats a candidate as a legal defect.

Run against a local Lexifina checkout: python amendment_audit.py /path/to/malaysia-law
Run the verified Penal Code metadata sample: python amendment_audit.py --sample penal_code_sample.json
No network requests, no external dependencies, no modifications to source texts.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from amendment_context import nested_ops, load_registry, resolve_commencement, gate_status

PROVISION = re.compile(r'^(art|sec|s)-(\d+)(?:-?([a-z]+(?:-[a-z]+)*))?\.md$', re.I)
DATE = re.compile(r'(?:\bIn force:|\blatest in force:)\s*(\d{4}-\d{2}-\d{2})', re.I)
OP = re.compile(r'^#\s*Section\s+\d+[a-z]*\.\s*(New sections?|Substitution of sections?|Deletion of sections?)\s+(.+?)\s*$', re.I)
ID = re.compile(r'\d+[a-z]*', re.I)
LIST = re.compile(r'\d+[a-z]*(?:\s*(?:,\s*|,?\s+(?:and|or)\s+)\d+[a-z]*)*', re.I)
# A line beginning with an integer slot or range, followed by an explicit status.
TOMBSTONE = re.compile(r'^\s*(\d+)(?:\s*[-–—−]\s*(\d+))?\.\s*\((Deleted|Repealed|Omitted|There (?:is|are) no)\b[^)]*\)\.?', re.I)
OWN_TOMBSTONE = re.compile(r'^\s*\d+[a-z]*\.\s*\((?:Deleted|Repealed|Omitted|Revoked|There (?:is|are) no)\b', re.I)
TARGET = re.compile(r'\[\s*Act\s+(\d+)\s*\][^\n]{0,200}?\bis amended\b', re.I)

def parse_file(name):
    m=PROVISION.fullmatch(name)
    if not m: return None
    return str(int(m[2]))+(m[3] or '').replace('-','').upper()

def extract_ops(heading):
    m=OP.fullmatch(heading.strip())
    if not m or not LIST.fullmatch(m[2]): return []
    op='insert' if m[1].lower().startswith('new') else 'substitute' if m[1].lower().startswith('substitution') else 'delete'
    return [(op,x.upper()) for x in ID.findall(m[2])]

def explicit_gaps(text):
    # More than one status marker may appear on a single paragraph line.
    result=set()
    for line in text.splitlines():
        for clause in re.split(r'(?<=\))\.?\s+(?=\d+\s*(?:[-–—−]\s*\d+)?\.)',line):
            m=TOMBSTONE.match(clause)
            if m:
                a,b=int(m[1]),int(m[2] or m[1]);
                if 0<=b-a<=1000: result.update(range(a,b+1))
    return result

def read(p): return p.read_text(encoding='utf-8-sig',errors='replace')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def extract_date(text):
    m=DATE.search(text)
    if not m: return None
    try: return date.fromisoformat(m[1]).isoformat()
    except ValueError: return None

def scan_folder(folder,root):
    index=defaultdict(list); declared=set(); page_count=0
    for p in sorted(folder.glob('*.md')):
        if p.name.startswith('page-'): page_count+=1
        key=parse_file(p.name)
        if key is None: continue
        t=read(p); body='\n'.join(t.splitlines()[1:]).strip()
        state='empty' if not body else 'tombstone' if OWN_TOMBSTONE.match(body) else 'present'
        index[key].append({'path':str(p.relative_to(root)), 'status':state, 'sha256':digest(p)})
        declared.update(explicit_gaps(body))
    numbers={int(k) for k in index if k.isdigit()}
    missing=set(range(1,max(numbers,default=0)+1))-numbers
    return {'folder':str(folder.relative_to(root)), 'provision_files':sum(len(v) for v in index.values()),'page_files':page_count,'duplicate_ids':[k for k,v in index.items() if len(v)>1],'numbering_gaps':sorted(missing),'explicitly_explained_gaps':sorted(missing&declared),'unresolved_gaps':sorted(missing-declared),'index':dict(index)}

def check_ops(base_date, amendment_date, as_of, ops, index, amendment, basis):
    out=[]
    for op,key,evidence in ops:
        entries=index.get(key,[])
        present=len(entries)==1 and entries[0]['status']=='present'
        ambiguous=len(entries)>1 or any(x['status']=='empty' for x in entries)
        if not amendment_date or not base_date: status='date_unknown'
        elif amendment_date>as_of: status='not_yet_effective'
        elif amendment_date<=base_date: status='pre_snapshot_not_a_pending_delta'
        elif ambiguous: status='target_ambiguous'
        elif op=='insert': status='insertion_present_review_text' if present else 'candidate_missing_insertion'
        elif op=='delete': status='candidate_unapplied_deletion' if present else 'deletion_not_present_review_history'
        else: status='candidate_substitution_review' if present else 'replacement_target_missing_review'
        out.append({'amendment':amendment,'target':key,'operation':op,'effective':amendment_date,'snapshot_date':base_date,'status':status,'target_evidence':entries,'amendment_evidence':evidence,'commencement_evidence':basis})
    return out

def audit(root,as_of,jurisdiction=None):
    principal={}; inventories=[]; amendments=[]; skipped=[]; unparsed_nested=[]
    registry=load_registry()
    for folder in [root/'constitution',*sorted((root/'acts').glob('*/*'))]:
        if not folder.is_dir(): continue
        name=folder.name; rd=folder/'README.md'
        if name=='constitution' or re.match(r'^\d+-',name):
            inv=scan_folder(folder,root); inventories.append({k:v for k,v in inv.items() if k!='index'})
            if name!='constitution': principal.setdefault(name.split('-')[0],[]).append((folder,inv,extract_date(read(rd)) if rd.exists() else None))
        elif re.match(r'^a\d+-',name,re.I): amendments.append(folder)
    results=[]
    for folder in amendments:
        rd=folder/'README.md'; date_ = extract_date(read(rd)) if rd.exists() else None
        targets=set(); ops=[]
        commencement_file=folder/'s-001.md'
        commencement_raw=commencement_file.read_bytes() if commencement_file.exists() else None
        act_id=folder.name.split('-')[0].upper()
        for p in sorted(folder.glob('*.md')):
            if not parse_file(p.name): continue
            t=read(p); lines=t.splitlines()
            if not lines: continue
            targets.update(TARGET.findall(t))
            evidence={'path':str(p.relative_to(root)), 'sha256':digest(p), 'amending_section':parse_file(p.name)}
            for op,key in extract_ops(lines[0]): ops.append((op,key,{**evidence,'extraction':'heading'}))
            nested,reason=nested_ops(t)
            if reason: unparsed_nested.append({**evidence,'reason':reason})
            for key,line in nested: ops.append(('insert',key,{**evidence,'extraction':'nested_container','line':line}))
        if not ops: continue
        # Only proceed for unambiguous single principal Act, with section files.
        if len(targets)!=1 or len(principal.get(next(iter(targets),''),[]))!=1:
            skipped.append({'amendment':folder.name,'reason':'unresolved or multiple principal targets','targets':sorted(targets),'operation_count':len(ops)});continue
        _,inv,base_date=principal[next(iter(targets))][0]
        if not inv['index']:
            skipped.append({'amendment':folder.name,'reason':'principal has no provision-file index','operation_count':len(ops)});continue
        for op,key,evidence in ops:
            commencement=resolve_commencement(act_id,evidence['amending_section'],date_,as_of,jurisdiction,commencement_raw,registry)
            basis={'readme':str(rd.relative_to(root)),'basis':'commencement screening; verify authoritative sources and regional text',**commencement}
            gate=gate_status(commencement)
            row=check_ops(base_date,commencement['effective'],as_of,[(op,key,evidence)],inv['index'],folder.name,basis)[0]
            if gate: row['status']=gate
            results.append(row)
    try: revision=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError): revision=None
    return {'scope':'local checkout, whole-section and conservative nested-container insertions; no automatic consolidation','revision':revision,'as_of':as_of,'jurisdiction':jurisdiction,'inventories':inventories,'skipped':skipped,'unparsed_nested':unparsed_nested,'operations':results,'counts':dict(Counter(r['status'] for r in results))}

def sample(path,as_of):
    data=json.loads(path.read_text()); rows=[]
    for a in data['amendments']:
        ops=[]
        for item in a['headings']:
            ops.extend((op,key,{'path':item['path'],'git_blob_sha1':item['sha']}) for op,key in extract_ops(item['heading']))
        rows.extend(check_ops(data['snapshot_date'],a['effective'],as_of,ops,data['target_index'],a['id'],a['basis']))
    gaps=set(data['numbering_gaps']); explained=set()
    for evidence in data['gap_evidence']: explained.update(explicit_gaps(evidence['status_lines']))
    return {'scope':'metadata sample transcribed from live public GitHub responses, not full-text corpus','source':data['source'],'as_of':as_of,'base_tree':data['base_tree'],'inventories':data['inventories'],'numbering_gaps':len(gaps),'explained_gaps':len(gaps&explained),'unresolved_gaps':sorted(gaps-explained),'operations':rows,'counts':dict(Counter(r['status'] for r in rows))}

class Tests(unittest.TestCase):
    def test_names(self):
        self.assertEqual([parse_file(x) for x in ['sec-012a.md','s-012-a.md','art-049a.md','page-011.md']],['12A','12A','49A',None])
    def test_ranges(self):
        self.assertEqual(explicit_gaps('58. (There is no s. 58). 59−60. (Deleted by F.M. Ord. 14 of 1953).\n61–62. (There are no ss. 61–62).'),set(range(58,63)))
    def test_ops(self):
        self.assertEqual(extract_ops('# Section 2. New sections 424a, 424b, 424c and 424d'),[('insert',x) for x in ['424A','424B','424C','424D']]); self.assertEqual(extract_ops('# Section 4. Deletion of section 309'),[('delete','309')]);self.assertEqual(extract_ops('# Section 4. Amendment of section 309'),[])
    def test_temporal(self):
        ops=[('insert','2',{}),('delete','1',{}),('substitute','1',{})]; idx={'1':[{'status':'present'}]}
        self.assertEqual([r['status'] for r in check_ops('2023-01-01','2025-01-01','2026-01-01',ops,idx,'A',{})],['candidate_missing_insertion','candidate_unapplied_deletion','candidate_substitution_review'])
        self.assertTrue(all(r['status']=='pre_snapshot_not_a_pending_delta' for r in check_ops('2025-01-01','2023-01-01','2026-01-01',ops,idx,'A',{})))
        self.assertTrue(all(r['status']=='not_yet_effective' for r in check_ops('2023-01-01','2027-01-01','2026-01-01',ops,idx,'A',{})))
    def test_unknown(self):
        self.assertEqual(check_ops(None,'2025-01-01','2026-01-01',[('insert','1',{})],{},'A',{})[0]['status'],'date_unknown')
    def test_local_checkout(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); base=root/'acts'/'2023'/'123-example'; amend=root/'acts'/'2025'/'a1-example-amendment'; base.mkdir(parents=True); amend.mkdir(parents=True)
            (base/'README.md').write_text('In force: 2023-01-01')
            (base/'sec-001.md').write_text('# Section 1. Example\n\n1. Synthetic text.\n2. (Deleted).')
            (base/'s-003.md').write_text('# Section 3. Example\n\n3. Synthetic text.')
            (amend/'README.md').write_text('In force: 2025-01-01')
            (amend/'s-002.md').write_text('# Section 2. New section 4\n\n2. Example [Act 123] is amended by inserting section 4.')
            (amend/'s-003.md').write_text('# Section 3. Deletion of section 3\n\n3. The Act is amended by deleting section 3.')
            result=audit(root,'2026-12-09')
            self.assertEqual(result['counts'],{'candidate_missing_insertion':1,'candidate_unapplied_deletion':1})
            self.assertEqual(result['inventories'][0]['explicitly_explained_gaps'],[2])
            self.assertEqual(result['inventories'][0]['unresolved_gaps'],[])
    def test_sample(self):
        r=sample(Path(__file__).with_name('penal_code_sample.json'),'2026-12-09');self.assertEqual(r['counts'],{'pre_snapshot_not_a_pending_delta':1,'candidate_missing_insertion':10,'candidate_substitution_review':2,'candidate_unapplied_deletion':1});self.assertEqual(r['unresolved_gaps'],[])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',nargs='?',type=Path);p.add_argument('--sample',type=Path);p.add_argument('--as-of',default='2026-12-09',type=lambda s:date.fromisoformat(s).isoformat());p.add_argument('--output',type=Path);p.add_argument('--jurisdiction',help='Exact registry jurisdiction slug, e.g. perlis; not a global applicability filter');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName('test_amendment_context'))
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if bool(a.root)==bool(a.sample): p.error('supply a repository root or --sample, not both')
    if a.sample and a.jurisdiction: p.error('--jurisdiction is not supported with --sample')
    result=sample(a.sample,a.as_of) if a.sample else audit(a.root.resolve(),a.as_of,a.jurisdiction)
    output=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if a.output:a.output.write_text(output,encoding='utf-8')
    else: print(output)
if __name__=='__main__':main()
