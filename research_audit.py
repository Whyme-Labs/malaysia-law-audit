#!/usr/bin/env python3
"""Research pilot: phased commencement, strict patch preconditions, numerical cross-checks.
Inputs are curated evidence transcriptions, never a purported authoritative consolidation.
"""
from __future__ import annotations
import argparse, copy, json, re, unicodedata, unittest
from datetime import date
from pathlib import Path
from collections import Counter

HERE=Path(__file__).parent

def norm(t):
    # Preserve words and punctuation; normalize presentation and whitespace only.
    t=unicodedata.normalize('NFC',t).replace('\u00a0',' ')
    return ' '.join(t.split())

def dates(schedule):
    out={}
    for phase in schedule:
        day=date.fromisoformat(phase['date'])
        for unit in phase['sections']:
            unit=str(unit)
            if unit in out and out[unit]!=day:
                raise ValueError(f'conflicting commencement for {unit}')
            out[unit]=day
    return out

def date_audit(a):
    actual=dates(a['phases']); expected={str(x) for x in a['expected_sections']}
    if set(actual)!=expected:
        raise ValueError('commencement coverage mismatch')
    fallback=date.fromisoformat(a['recorded_date']) if a.get('recorded_date') else None
    return {'act':a['act'],'sections':len(actual),'phases':len(set(actual.values())),
            'discrepancies':[{'section':s,'actual':str(d),'recorded':str(fallback),'days_early':(d-fallback).days} for s,d in actual.items() if fallback is not None and fallback!=d],
            'evidence':a['sources']}

def replay(text, edits):
    """Atomic batch. Fail closed if exact normalized anchor is absent/nonunique.
    A nearby match is evidence only and never silently applied.
    """
    original=norm(text); result=original; statuses=[]
    for e in edits:
        anchor=norm(e['old']); new=norm(e['new'])
        if not anchor: raise ValueError('empty anchor')
        n=result.count(anchor)
        if n!=1:
            statuses.append({'status':'missing_anchor' if not n else 'ambiguous_anchor','anchor':anchor,'count':n})
            return {'status':'blocked','text':original,'operations':statuses}
        result=result.replace(anchor,new,1);statuses.append({'status':'applied','anchor':anchor,'count':n})
    return {'status':'applied','text':norm(result),'operations':statuses}

def patch_audit(case):
    r=replay(case['base_excerpt'],case['edits']); proposed=replay(case['base_excerpt'],case.get('review_edits',case['edits']))
    return {'id':case['id'],'strict_status':r['status'],'operations':r['operations'],
            'review_only_status':proposed['status'],'review_matches_expected_excerpt':proposed['status']=='applied' and proposed['text']==norm(case['reprint_excerpt']),
            'expected_excerpt_basis':case.get('expected_excerpt_basis','independently inspected English 2026 reprint'),
            'sources':case['sources']}

def penalty_check(row):
    # Compare typed quantities, not prose; null means unspecified, not zero.
    # Separate offense variants by subsection and condition. These are scalar
    # consistency checks, not equivalent sentencing models.
    a,b=row['penal'],row['procedure']; fields=set(a)|set(b)
    if set(a)!=set(b): return {'id':row['id'],'status':'incomplete_schema','differences':sorted(set(a)^set(b))}
    diffs={k:{'penal':a[k],'procedure':b[k]} for k in sorted(fields) if a[k]!=b[k]}
    invalid=[]
    for name,v in [('penal',a),('procedure',b)]:
        for lower,upper in [('prison_min_months','prison_max_months'),('fine_min_myr','fine_max_myr')]:
            if v.get(lower) is not None and v.get(upper) is not None and v[lower]>v[upper]:invalid.append(f'{name}:{lower}>{upper}')
    return {'id':row['id'],'status':'invalid_range' if invalid else 'mismatch' if diffs else 'match','differences':diffs,'invalid':invalid,'sources':row.get('sources',[])}

def mutation_experiment(rows):
    detected=0; mutations=0
    for row in rows:
        for field,value in row['procedure'].items():
            if type(value) is not int: continue
            mutated=copy.deepcopy(row);mutated['procedure'][field]=value+1
            mutations+=1;detected+=penalty_check(mutated)['status'] in {'mismatch','invalid_range'}
    return {'mutations':mutations,'detected':detected}

def audit(data):
    penalty=[penalty_check(r) for r in data['penalties']]
    return {'scope':'Curated public evidence; not a whole-corpus audit or legal opinion.', 'commencement':[date_audit(a) for a in data['commencements']], 'patches':[patch_audit(p) for p in data['patches']], 'penalties':penalty,'penalty_counts':dict(Counter(x['status'] for x in penalty)), 'penalty_mutations':mutation_experiment(data['penalties']), 'corpus_quality':data['corpus_quality'],'company_sample':data['company_sample']}

class Tests(unittest.TestCase):
    def test_dates(self): self.assertEqual(dates([{'date':'2025-01-01','sections':[2,3]}])['2'],date(2025,1,1))
    def test_conflict(self):
        with self.assertRaises(ValueError): dates([{'date':'2025-01-01','sections':[2]},{'date':'2025-02-01','sections':[2]}])
    def test_coverage(self):
        with self.assertRaises(ValueError): date_audit({'act':'X','phases':[],'expected_sections':[2],'sources':[]})
    def test_replace(self): self.assertEqual(replay('a b c',[{'old':'b','new':'d'}])['text'],'a d c')
    def test_missing(self): self.assertEqual(replay('a b c',[{'old':'z','new':''}])['status'],'blocked')
    def test_ambiguous(self): self.assertEqual(replay('a b b',[{'old':'b','new':''}])['operations'][0]['status'],'ambiguous_anchor')
    def test_atomic(self): self.assertEqual(replay('a b',[{'old':'a','new':'c'},{'old':'z','new':''}])['text'],'a b')
    def test_words_not_normalized(self): self.assertEqual(replay('consulting with the Minister',[{'old':'consulting the Minister','new':''}])['status'],'blocked')
    def test_numeric(self): self.assertEqual(penalty_check({'id':'a','penal':{'x':12},'procedure':{'x':13}})['status'],'mismatch')
    def test_unspecified(self): self.assertEqual(penalty_check({'id':'a','penal':{'x':None},'procedure':{'x':0}})['status'],'mismatch')
    def test_duplicate_variants(self):
        r=json.loads((HERE/'evidence.json').read_text());self.assertEqual(len({x['id'] for x in r['penalties']}),12)
    def test_real(self):
        r=audit(json.loads((HERE/'evidence.json').read_text()));self.assertEqual(r['penalty_counts'],{'match':12});self.assertEqual(len(r['commencement'][0]['discrepancies']),13);self.assertEqual(r['patches'][0]['strict_status'],'blocked');self.assertTrue(r['patches'][0]['review_matches_expected_excerpt']);self.assertEqual(r['patches'][1]['strict_status'],'applied');self.assertEqual(r['penalty_mutations']['mutations'],r['penalty_mutations']['detected'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',type=Path,default=HERE/'evidence.json');p.add_argument('--output',type=Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test: unittest.main(argv=['research_audit.py'],verbosity=2)
    else:
        out=json.dumps(audit(json.loads(a.evidence.read_text())),indent=2,ensure_ascii=False)+'\n'
        if a.output:a.output.write_text(out,encoding='utf-8')
        else:print(out)
