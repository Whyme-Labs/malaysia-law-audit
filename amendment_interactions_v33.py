#!/usr/bin/env python3
"""v0.33: bounded order sensitivity, not historical or legal contradiction proof."""
from __future__ import annotations
import argparse
import itertools
import json
import math
import unittest
from collections import Counter
from pathlib import Path
from reference_spans import ROOT, PIN, git, require, sha256
from reference_context_v30 import Sources, context_index, operations, literal_edges
from amendment_replay_v31 import Operation, from_record, touched, all_initial_states, replay_prefix, oracle, snapshot, cross_instrument_interactions
from commencement_v32 import start_relation

CLASSES = ('both_rejected','only_ab_succeeds','only_ba_succeeds','both_same_projection','both_different_projection')

def projection(s):
    # Per-slot full histories count; global application order alone does not.
    return s['slots']

def classify(ab, ba):
    a = bool(ab) and ab[-1][0]=='ok'
    b = bool(ba) and ba[-1][0]=='ok'
    if not a and not b: return 0
    if a and not b: return 1
    if b and not a: return 2
    return 3 if projection(ab[-1][1])==projection(ba[-1][1]) else 4

def latest_projection(trace):
    if trace[-1][0]!='ok':return None
    return [(s['id'],s['versions'][-1][1],s['versions'][-1][0]) for s in trace[-1][1]['slots']]

def evaluate(a,b):
    require(a.principal==b.principal and a.event!=b.event,'Pair scope/identity mismatch')
    ids=sorted(touched(a)|touched(b))
    rows=[]; counts=Counter(); witnesses={}
    for initial in all_initial_states(a.principal,ids):
        ab=replay_prefix(initial,[a,b]);ba=replay_prefix(initial,[b,a])
        oa=oracle(initial,[a,b]);ob=oracle(initial,[b,a])
        require(ab==oa and ba==ob,'Independent journal oracle disagrees')
        code=classify(ab,ba)
        if code in (3,4):
            require((latest_projection(ab)==latest_projection(ba))==(code==3),
                    'Latest-event abstraction differs from full local journal')
        key=[(s.ident,s.active) for s in initial.slots]
        rows.append({'initial':key,'class':code})
        name=CLASSES[code];counts[name]+=1
        if name not in witnesses:
            witnesses[name]={'initial':snapshot(initial),'ab_trace':ab,'ba_trace':ba}
    expected=sum(math.perm(len(ids),k)*2**k for k in range(len(ids)+1))
    require(len(rows)==expected and len({tuple(tuple(x) for x in r['initial']) for r in rows})==expected,'Initial-state coverage mismatch')
    return {'identifiers':ids,'states':len(rows),'counts':{k:counts[k] for k in CLASSES},
            'order_sensitive':bool(counts[CLASSES[1]]+counts[CLASSES[2]]+counts[CLASSES[4]]),
            'rows':rows,'witnesses':witnesses}

def pairs(records):
    by_id={r['operation_id']:r for r in records}
    require(len(by_id)==len(records),'Duplicate operations')
    out=[]
    for a,b in itertools.combinations(sorted(records,key=lambda r:r['operation_id']),2):
        if a['principal_act']!=b['principal_act']:continue
        shared=touched(from_record(a))&touched(from_record(b))
        if shared:
            out.append((a,b,sorted(shared)))
    return out

def synthetic():
    def ins(e,t,k):return Operation(e,'999','insert',t,k)
    def rep(e,t):return Operation(e,'999','replace',t)
    def delete(e,t):return Operation(e,'999','delete',t)
    return [
        ('same_anchor',ins('a','10','9'),ins('b','11','9')),
        ('competing_replacements',rep('a','9'),rep('b','9')),
        ('double_delete',delete('a','9'),delete('b','9')),
        ('delete_replace',delete('a','9'),rep('b','9')),
        ('disjoint_edits',delete('a','9'),rep('b','10')),
        ('insert_chain',ins('a','10','9'),ins('b','11','10')),
        ('delete_anchor',delete('a','9'),ins('b','10','9')),
    ]

def shape(o):
    return {'event':o.event,'kind':o.kind,'target':o.target,'after':o.after,'principal':o.principal}

def lean_report(experiments):
    base=(ROOT/'formal/AmendmentInteractionModel.lean').read_text()
    out=[base,'','namespace AmendmentInteraction','']
    for i,(a,b,r) in enumerate(experiments):
        nums={s:j+1 for j,s in enumerate(r['identifiers'])}
        def edit(o,e):
            if o.kind=='insert':return f'.insert {nums[o.target]} {nums[o.after]} {e}'
            return f'.{o.kind} {nums[o.target]} {e}'
        def key(xs):
            return '['+', '.join(f'({nums[s]}, {str(v).lower()})' for s,v in xs)+']'
        entries=',\n  '.join(f'({key(x["initial"])}, {x["class"]})' for x in r['rows'])
        ids='['+', '.join(str(x) for x in nums.values())+']'
        counts='['+', '.join(str(r['counts'][k]) for k in CLASSES)+']'
        out.extend([f'def a{i} : Edit := {edit(a,1)}',f'def b{i} : Edit := {edit(b,2)}',
                    f'def rows{i} : List (List (Nat × Bool) × Nat) := [\n  {entries}]',
                    f'theorem pair{i}_rows : checkRows a{i} b{i} rows{i} = true := by decide',
                    f'theorem pair{i}_coverage : coverage {ids} rows{i} = true := by decide',
                    f'theorem pair{i}_counts : tally {ids} a{i} b{i} = {counts} := by decide',
                    f'theorem pair{i}_mutant : checkRows a{i} b{i} [({key(r["rows"][0]["initial"])}, {(r["rows"][0]["class"]+1)%5})] = false := by decide',''])
    out.append('end AmendmentInteraction')
    return '\n'.join(out)+'\n'

def run(corpus,context_path,replay_path,commencement_path,output,lean):
    sources=Sources(corpus); rev=git(ROOT,'rev-parse','HEAD')
    raws=[p.read_bytes() for p in (context_path,replay_path,commencement_path)]
    ctx,replay,comm=map(json.loads,raws)
    for r,v in zip((ctx,replay,comm),('v0.30','v0.31','v0.32')):
        require(r['version']==v and r['corpus_revision']==PIN and r['research_revision']==rev,'Upstream provenance mismatch')
    require(replay['input_context_sha256']==sha256(raws[0]) and comm['context_sha256']==sha256(raws[0]) and comm['replay_sha256']==sha256(raws[1]),'Upstream hash mismatch')
    indexes={i:context_index(sources,i) for i in sorted({r['source'].rsplit('/',1)[0] for r in ctx['results']})}
    records=operations(sources,indexes);edges=literal_edges(records)
    require(records==ctx['operation_candidates'] and edges==ctx['literal_dependency_edges'] and len(records)==84 and len(edges)==2,'Source inventory drift')
    cross=cross_instrument_interactions(records)
    require(cross==replay['cross_instrument_interactions'] and len(cross)==6,'Cross interaction drift')
    bindings={b['operation_id']:b for b in comm['bindings']}
    require(len(bindings)==84 and set(bindings)=={r['operation_id'] for r in records} and all(not b['legal_replay_eligible'] for b in bindings.values()),'Binding scope or legal promotion')
    pp=pairs(records)
    cross_ids={tuple(sorted(x['operation_ids'])) for x in cross}
    found_cross={tuple(sorted((a['operation_id'],b['operation_id']))) for a,b,_ in pp if a['amending_instrument']!=b['amending_instrument']}
    require(found_cross==cross_ids,'Cross pairs not conserved')
    edge_ids={tuple(sorted((e['anchor_operation_id'],e['insertion_operation_id']))) for e in edges}
    require(edge_ids<={tuple(sorted((a['operation_id'],b['operation_id']))) for a,b,_ in pp},'Literal dependency omitted')
    experiments=[]; source_reports=[]
    for ra,rb,shared in pp:
        a,b=from_record(ra),from_record(rb); r=evaluate(a,b);experiments.append((a,b,r))
        same=ra['amending_instrument']==rb['amending_instrument']
        la,lb=bindings[a.event]['label'],bindings[b.event]['label']
        source_reports.append({'a':{**shape(a),'instrument':ra['amending_instrument'],'section':ra['amending_section'],'source':ra['source']},
                               'b':{**shape(b),'instrument':rb['amending_instrument'],'section':rb['amending_section'],'source':rb['source']},
                               'same_instrument':same,'shared_identifiers':shared,
                               'literal_dependency':tuple(sorted((a.event,b.event))) in edge_ids,
                               'labels':[la,lb],'literal_start_relation':start_relation(la,lb,same_instrument=same),
                               'effective_order':'unknown','legal_replay_eligible':False,**r})
    control_reports=[]
    for name,a,b in synthetic():
        r=evaluate(a,b);experiments.append((a,b,r));control_reports.append({'name':name,**r})
    agg=Counter()
    for r in source_reports:agg.update(r['counts'])
    sens=sum(r['order_sensitive'] for r in source_reports)
    counts={'operations':len(records),'source_pairs':len(pp),'same_instrument_pairs':len(pp)-len(cross),
            'cross_instrument_pairs':len(cross),'literal_dependencies':len(edges),
            'source_initial_states':sum(r['states'] for r in source_reports),
            'source_order_trials':2*sum(r['states'] for r in source_reports),
            'source_order_sensitive_pairs':sens,
            'cross_instrument_order_sensitive_pairs':sum(r['order_sensitive'] for r in source_reports if not r['same_instrument']),
            'synthetic_pairs':len(control_reports),'synthetic_initial_states':sum(r['states'] for r in control_reports),
            'oracle_disagreements':0,'generated_lean_theorems':4*len(experiments),'legal_replays_eligible':0}
    require(sum(agg.values())==counts['source_initial_states'],'Aggregate conservation failed')
    out={'version':'v0.33','corpus_revision':PIN,'research_revision':rev,
         'inputs':{'context':sha256(raws[0]),'replay':sha256(raws[1]),'commencement':sha256(raws[2])},
         'scope':'Exhaustive local two-operation conditional model. Not legal chronology, authoritative historical state, or contradiction finding.',
         'counts':counts,'source_class_totals':dict(agg),'source_pairs':source_reports,'synthetic_controls':control_reports}
    for p in (output,lean):
        require(not p.exists() and p.resolve()!=sources.root and sources.root not in p.resolve().parents,'Invalid output path')
    require(output.resolve()!=lean.resolve(),'Output collision')
    output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    lean.write_text(lean_report(experiments))
    print(json.dumps({'counts':counts,'source_class_totals':dict(agg),
                      'pairs':[{k:r[k] for k in ('a','b','same_instrument','shared_identifiers','labels','literal_start_relation','counts','order_sensitive')} for r in source_reports],
                      'report_sha256':sha256(output.read_bytes()),'lean_sha256':sha256(lean.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def test_controls(self):
        r={name:evaluate(a,b) for name,a,b in synthetic()}
        for k in ('same_anchor','competing_replacements'):
            self.assertGreater(r[k]['counts']['both_different_projection'],0)
        self.assertFalse(r['double_delete']['order_sensitive'])
        self.assertGreater(r['delete_replace']['counts']['only_ba_succeeds'],0)
        self.assertFalse(r['disjoint_edits']['order_sensitive'])
        self.assertGreater(r['insert_chain']['counts']['only_ab_succeeds'],0)
        self.assertFalse(r['delete_anchor']['order_sensitive'])
    def test_scope(self):
        with self.assertRaises(ValueError):
            evaluate(Operation('a','1','delete','9'),Operation('b','2','delete','9'))
    def test_identity(self):
        with self.assertRaises(ValueError):
            evaluate(Operation('a','1','delete','9'),Operation('a','1','replace','9'))
    def test_state_count(self):
        a,b=synthetic()[0][1:]
        self.assertEqual(evaluate(a,b)['states'],79)
    def test_lean_generation(self):
        a,b=synthetic()[0][1:]
        s=lean_report([(a,b,evaluate(a,b))])
        self.assertEqual(s.count('theorem pair0_'),4)
        self.assertIn('pair0_mutant',s)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path)
    p.add_argument('--context',type=Path);p.add_argument('--replay',type=Path)
    p.add_argument('--commencement',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--lean',type=Path);p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:unittest.main(argv=['amendment_interactions_v33.py'],verbosity=2)
    elif not all((a.corpus,a.context,a.replay,a.commencement,a.output,a.lean)):p.error('supply corpus and all five paths or --self-test')
    else:run(a.corpus,a.context,a.replay,a.commencement,a.output,a.lean)
