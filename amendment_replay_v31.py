#!/usr/bin/env python3
"""v0.31: immutable provision slots and bounded conditional amendment replay.

This is a model of structural edits, not a historical consolidation.
Source-derived operations lack verified commencement and pre-state. They
remain deferred for real replay; finite experiments use explicit synthetic
states, dates/order hypotheses, and a separate executable oracle.
"""
from __future__ import annotations
import argparse
import itertools
import json
import re
import unittest
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from reference_context_v30 import Sources, context_index, operations, literal_edges

IDENT = re.compile(r'\d+[A-Z]*')
CAP = 6

@dataclass(frozen=True)
class Version:
    event: str
    active: bool

@dataclass(frozen=True)
class Slot:
    ident: str
    versions: tuple[Version, ...]
    @property
    def active(self):
        return self.versions[-1].active

@dataclass(frozen=True)
class State:
    principal: str
    jurisdiction: str
    slots: tuple[Slot, ...]
    applied: tuple[str, ...] = ()

@dataclass(frozen=True)
class Operation:
    event: str
    principal: str
    kind: str
    target: str
    after: str | None = None

@dataclass(frozen=True)
class Scheduled:
    event: str
    effective: date | None
    jurisdiction: str | None
    basis: str | None
    # Only synthetic assumptions are accepted in this prototype.
    synthetic: bool = True

class TransitionError(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise TransitionError(reason)

def validate_state(s):
    need(bool(s.principal) and bool(s.jurisdiction), 'state_scope_missing')
    need(len({x.ident for x in s.slots}) == len(s.slots), 'duplicate_slot')
    need(len(set(s.applied)) == len(s.applied), 'duplicate_applied_event')
    for x in s.slots:
        need(bool(IDENT.fullmatch(x.ident)) and bool(x.versions), 'invalid_slot')
        need(all(isinstance(v.active, bool) and bool(v.event) for v in x.versions), 'invalid_version')
        need(len({v.event for v in x.versions}) == len(x.versions), 'duplicate_version')

def validate_op(op):
    need(bool(op.event) and bool(op.principal) and bool(IDENT.fullmatch(op.target)), 'invalid_operation')
    need(op.kind in {'insert','delete','replace'}, 'unsupported_operation')
    if op.kind == 'insert':
        need(op.after is not None and bool(IDENT.fullmatch(op.after)) and op.after != op.target, 'invalid_anchor')
    else:
        need(op.after is None, 'unexpected_anchor')

def transition(state, op, *, destructive_mutant=False):
    """One immutable structural transition. The mutant is benchmark-only."""
    validate_state(state)
    validate_op(op)
    need(state.principal == op.principal, 'principal_scope_mismatch')
    need(op.event not in state.applied, 'event_already_applied')
    slots = list(state.slots)
    ix = {s.ident:i for i,s in enumerate(slots)}
    if op.kind == 'insert':
        need(op.target not in ix, 'target_slot_already_exists')
        need(op.after in ix, 'anchor_slot_missing')
        # A tombstone is a valid POSITIONAL anchor, not an active provision.
        slots.insert(ix[op.after]+1,Slot(op.target,(Version(op.event,True),)))
    else:
        need(op.target in ix, 'target_slot_missing')
        pos = ix[op.target]
        old = slots[pos]
        need(old.active, 'target_slot_inactive')
        if destructive_mutant and op.kind == 'delete':
            slots.pop(pos)
        else:
            slots[pos] = replace(old, versions=old.versions+(Version(op.event,op.kind=='replace'),))
    out = State(state.principal,state.jurisdiction,tuple(slots),state.applied+(op.event,))
    validate_state(out)
    return out

def snapshot(s):
    return {'principal':s.principal,'jurisdiction':s.jurisdiction,
            'slots':[{'id':x.ident,'versions':[[v.event,v.active] for v in x.versions]} for x in s.slots],
            'active_ids':[x.ident for x in s.slots if x.active],
            'applied':list(s.applied)}

def strict_replay(initial, ops, schedule, as_of):
    """No implicit order/date/jurisdiction; no partial success from an invalid plan.
    All supported plans are hypothetical, not reviewed legal commencement plans.
    """
    validate_state(initial)
    by_id = {o.event:o for o in ops}
    need(len(by_id)==len(ops), 'duplicate_operation_event')
    for o in ops:
        validate_op(o)
        need(o.principal==initial.principal,'principal_scope_mismatch')
    if len(schedule)!=len(ops) or {s.event for s in schedule} != set(by_id):
        return {'status':'deferred','reason':'incomplete_or_duplicate_schedule'}
    need(isinstance(as_of,date),'invalid_as_of')
    for entry in schedule:
        if entry.effective is None or entry.jurisdiction is None or not entry.basis:
            return {'status':'deferred','reason':'unknown_commencement_or_jurisdiction'}
        if not entry.synthetic:
            return {'status':'deferred','reason':'authoritative_plan_not_supported'}
        if entry.jurisdiction!=initial.jurisdiction:
            return {'status':'deferred','reason':'jurisdiction_mismatch'}
        need(isinstance(entry.effective,date),'invalid_effective_date')
    if any(a.effective>b.effective for a,b in zip(schedule,schedule[1:])):
        return {'status':'deferred','reason':'nonchronological_schedule'}
    if len(initial.applied):
        return {'status':'deferred','reason':'initial_state_not_a_fresh_scenario'}
    s=initial
    timeline=[]
    for row in schedule:
        if row.effective>as_of:
            continue
        try:
            s=transition(s,by_id[row.event])
        except TransitionError as e:
            # Prefix is diagnostic only; never publish it as a successful state.
            return {'status':'rejected','reason':str(e),'failed_event':row.event,
                    'diagnostic_prefix':timeline,'legal_status':'not_a_consolidation'}
        timeline.append({'event':row.event,'effective':row.effective.isoformat(),'state':snapshot(s)})
    return {'status':'conditional_scenario','state':snapshot(s),'timeline':timeline,
            'future_events':[r.event for r in schedule if r.effective>as_of],
            'legal_status':'not_a_consolidation'}

def initial_state(principal, ordered):
    return State(principal,'synthetic',tuple(Slot(ident,(Version('initial:'+ident,active),)) for ident,active in ordered))

def replay_prefix(initial, schedule, *, mutant=False):
    s=initial
    trace=[]
    for o in schedule:
        try:
            s=transition(s,o,destructive_mutant=mutant)
            trace.append(('ok',snapshot(s)))
        except TransitionError as e:
            trace.append(('rejected',str(e),snapshot(s)))
            break
    return trace

def oracle(initial, schedule):
    """Independent bounded reference: order vector plus a per-ID event journal.
    Does not call transition, validate_op, snapshot, or replay_prefix.
    Inputs are well-formed fixture operations in one principal.
    """
    order=[s.ident for s in initial.slots]
    journal={s.ident:[[v.event,v.active] for v in s.versions] for s in initial.slots}
    done=list(initial.applied)
    trace=[]
    def view():
        return {'principal':initial.principal,'jurisdiction':initial.jurisdiction,
                'slots':[{'id':i,'versions':[v.copy() for v in journal[i]]} for i in order],
                'active_ids':[i for i in order if journal[i][-1][1]],'applied':done.copy()}
    for op in schedule:
        error=None
        if op.event in done:
            error='event_already_applied'
        elif op.kind=='insert':
            if op.target in journal:
                error='target_slot_already_exists'
            elif op.after not in journal:
                error='anchor_slot_missing'
            else:
                pos=order.index(op.after)
                order[pos+1:pos+1]=[op.target]
                journal[op.target]=[[op.event,True]]
        elif op.target not in journal:
            error='target_slot_missing'
        elif not journal[op.target][-1][1]:
            error='target_slot_inactive'
        else:
            journal[op.target].append([op.event,op.kind!='delete'])
        if error:
            trace.append(('rejected',error,view()))
            break
        done.append(op.event)
        trace.append(('ok',view()))
    return trace

def touched(o):
    return {o.target} | ({o.after} if o.after else set())

def from_record(r):
    op=Operation(r['operation_id'],r['principal_act'],r['operation'],r['target'],r.get('after'))
    validate_op(op)
    require(r['commencement']=='unverified' and r['review_required'] is True and r['ir_eligible'] is False,
            'Source operation unexpectedly promoted')
    return op

def components(records):
    """Undirected interaction groups; shared identifier is not effective order."""
    groups=defaultdict(list)
    for r in records:
        groups[(r['amending_instrument'],r['principal_act'])].append(r)
    out=[]
    for (inst,principal),rs in sorted(groups.items()):
        remaining={r['operation_id']:from_record(r) for r in rs}
        while remaining:
            seed=min(remaining)
            block=[remaining.pop(seed)]
            ids=touched(block[0])
            changed=True
            while changed:
                changed=False
                for k in sorted(list(remaining)):
                    if touched(remaining[k]) & ids:
                        item=remaining.pop(k)
                        block.append(item)
                        ids |= touched(item)
                        changed=True
            out.append({'instrument':inst,'principal':principal,'operation_ids':sorted(o.event for o in block),
                        'touched_identifiers':sorted(ids),'effective_order':'unknown',
                        'status':'deferred_unknown_commencement'})
    require(sum(len(x['operation_ids']) for x in out)==len(records),'Component conservation failed')
    return out

def cross_instrument_interactions(records):
    # Shared targets/anchors across amendment instruments require separate
    # version and jurisdiction alignment; do not imply a dependency direction.
    groups=defaultdict(list)
    for r in records:
        groups[r['principal_act']].append(r)
    out=[]
    for principal,rs in sorted(groups.items()):
        for a,b in itertools.combinations(sorted(rs,key=lambda x:x['operation_id']),2):
            if a['amending_instrument']==b['amending_instrument']:
                continue
            common=touched(from_record(a)) & touched(from_record(b))
            if common:
                out.append({'principal':principal,'operation_ids':[a['operation_id'],b['operation_id']],
                            'shared_identifiers':sorted(common),'effective_order':'unknown','review_required':True})
    return out

def candidate_schedules(ops, precedence=()):
    """Enumerate all ordered subsets, subject to explicitly supplied precedence.
    An edge is conditional on both endpoints being selected. No document-order inference.
    """
    require(len(ops)<=CAP,'Schedule cap exceeded')
    ids={o.event for o in ops}
    require(len(ids)==len(ops),'Duplicate schedule event')
    edges=set(precedence)
    require(all(a in ids and b in ids and a!=b for a,b in edges),'Invalid explicit precedence')
    # Reject cyclic constraints, even if a subset would hide them.
    left=set(ids)
    while left:
        roots={x for x in left if not any(b==x and a in left for a,b in edges)}
        require(bool(roots),'Cyclic explicit precedence')
        left-=roots
    for n in range(len(ops)+1):
        for schedule in itertools.permutations(ops,n):
            ix={o.event:i for i,o in enumerate(schedule)}
            if all(a not in ix or b not in ix or ix[a]<ix[b] for a,b in edges):
                yield schedule

def all_initial_states(principal, ids):
    """All absent/active/tombstone combinations AND all orders of present IDs."""
    ids=sorted(ids)
    require(len(ids)<=CAP,'Initial-state cap exceeded')
    for status in itertools.product((None,False,True),repeat=len(ids)):
        existing=[(i,x) for i,x in zip(ids,status) if x is not None]
        for ordered in itertools.permutations(existing):
            yield initial_state(principal,ordered)

def experiment(ops, *, destructive=True):
    need(len({o.principal for o in ops})==1,'mixed_principal_fixture')
    ids=set().union(*(touched(o) for o in ops))
    schedules=list(candidate_schedules(ops))
    counters=Counter()
    witness=None
    for initial in all_initial_states(ops[0].principal,ids):
        counters['initial_states']+=1
        for schedule in schedules:
            counters['scenario_count']+=1
            actual=replay_prefix(initial,schedule)
            expected=oracle(initial,schedule)
            if actual!=expected:
                counters['oracle_disagreements']+=1
            counters['successful_scenarios']+=int(not actual or actual[-1][0]=='ok')
            counters['rejected_scenarios']+=int(bool(actual) and actual[-1][0]=='rejected')
            if destructive:
                bad=replay_prefix(initial,schedule,mutant=True)
                if bad!=actual:
                    counters['mutant_trace_disagreements']+=1
                if (not actual or actual[-1][0]=='ok') and bad and bad[-1][0]=='rejected':
                    counters['mutant_false_rejections']+=1
                    if witness is None:
                        witness={'initial':snapshot(initial),'schedule':[o.event for o in schedule],
                                 'correct_final':actual[-1][1],'mutant_failure':bad[-1][1]}
    counters['schedules_per_initial']=len(schedules)
    require(counters['oracle_disagreements']==0,'Independent replay oracle disagreement')
    require(counters['scenario_count']==counters['successful_scenarios']+counters['rejected_scenarios'],'Scenario conservation')
    return {'counts':{k:counters[k] for k in ['initial_states','schedules_per_initial','scenario_count',
                    'successful_scenarios','rejected_scenarios','oracle_disagreements',
                    'mutant_trace_disagreements','mutant_false_rejections']},
            'false_rejection_witness':witness}

def run(corpus,context_path,output):
    sources=Sources(corpus)
    output=output.resolve()
    require(not output.exists() and output!=sources.root and sources.root not in output.parents,'Invalid output')
    context_raw=context_path.read_bytes()
    context=json.loads(context_raw)
    require(context['version']=='v0.30' and context['corpus_revision']==PIN and
            context['research_revision']==git(ROOT,'rev-parse','HEAD'),'Context provenance mismatch')
    # Recompute candidate extraction from exact source blobs rather than trust
    # just the input artifact's count or asserted relationships.
    instruments=sorted({r['source'].rsplit('/',1)[0] for r in context['results']})
    indexes={inst:context_index(sources,inst) for inst in instruments}
    records=operations(sources,indexes)
    edges=literal_edges(records)
    require(records==context['operation_candidates'] and edges==context['literal_dependency_edges'],'Operation/edge replay mismatch')
    require(len(records)==84 and len(edges)==2,'Frozen v0.30 expected inventory drift')
    by_id={r['operation_id']:r for r in records}
    require(len(by_id)==len(records),'Duplicate operation ID')
    comps=components(records)
    cross=cross_instrument_interactions(records)
    experiments=[]
    for edge in edges:
        a,b=(by_id[edge[k]] for k in ('anchor_operation_id','insertion_operation_id'))
        require(a['principal_act']==b['principal_act'] and a['amending_instrument']==b['amending_instrument'],'Edge scope drift')
        require(edge['effective_order']=='unknown','Unreviewed order promotion')
        ops=[from_record(a),from_record(b)]
        result=experiment(ops)
        if edge['relation']=='deleted_positional_anchor':
            require(result['counts']['mutant_false_rejections']>0,'Destructive deletion mutant not detected')
        experiments.append({'edge':edge,'amending_instrument':a['amending_instrument'],'principal':a['principal_act'],
                            'operation_shapes':[{'event':o.event,'kind':o.kind,'target':o.target,'after':o.after} for o in ops],
                            'initial_state_scope':'exhaustive synthetic local slots only; no historical pre-state asserted',
                            **result})
    # Prove source-derived candidates cannot accidentally execute as legal plans.
    deferrals=[]
    for r in records:
        op=from_record(r)
        initial=initial_state(op.principal,[])
        deferred=strict_replay(initial,[op],[Scheduled(op.event,None,None,None)],date(2026,12,9))
        require(deferred=={'status':'deferred','reason':'unknown_commencement_or_jurisdiction'},'Unknown commencement was promoted')
        deferrals.append({'operation_id':op.event,**deferred})
    # Separate three-operation synthetic stress test: delete an anchor, insert
    # two different sections after it. Same-anchor order need not commute.
    synthetic=[Operation('delete','999','delete','9'),Operation('insert_a','999','insert','10','9'),
               Operation('insert_b','999','insert','11','9')]
    stress=experiment(synthetic)
    require(stress['counts']['mutant_false_rejections']>0,'Stress mutant survived')
    counts={'source_operation_candidates':len(records),'real_operations_deferred':len(deferrals),
            'same_instrument_components':len(comps),'nontrivial_components':sum(len(c['operation_ids'])>1 for c in comps),
            'cross_instrument_interaction_pairs':len(cross),'literal_edges':len(edges),
            'source_edge_scenarios':sum(e['counts']['scenario_count'] for e in experiments),
            'source_edge_mutant_false_rejections':sum(e['counts']['mutant_false_rejections'] for e in experiments),
            'synthetic_stress_scenarios':stress['counts']['scenario_count'],
            'synthetic_stress_mutant_false_rejections':stress['counts']['mutant_false_rejections'],
            'oracle_disagreements':0,'authoritative_consolidations':0}
    report={'version':'v0.31','corpus_revision':PIN,'research_revision':git(ROOT,'rev-parse','HEAD'),
            'input_context_sha256':sha256(context_raw),'counts':counts,
            'scope':'Finite conditional structural replay; no historical pre-state, commencement or legal effect verified',
            'components':comps,'cross_instrument_interactions':cross,'real_replay_deferrals':deferrals,
            'source_edge_experiments':experiments,'synthetic_stress':stress}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as f:
        f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b'\n')
    print(json.dumps({'counts':counts,'edge_experiments':[{'instrument':e['amending_instrument'],
                        'principal':e['principal'],'shapes':e['operation_shapes'],'counts':e['counts']} for e in experiments],
                      'report_sha256':sha256(output.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def setUp(self):
        self.base=initial_state('53',[('109',True),('110A',True),('111',True)])
        self.d=Operation('d','53','delete','110A')
        self.i=Operation('i','53','insert','110B','110A')
    def test_tombstone_history(self):
        s=transition(self.base,self.d)
        self.assertEqual(snapshot(s)['active_ids'],['109','111'])
        self.assertEqual([x.ident for x in s.slots],['109','110A','111'])
        self.assertEqual(s.slots[1].versions,(Version('initial:110A',True),Version('d',False)))
        self.assertTrue(self.base.slots[1].active)
    def test_positional_anchor_both_orders(self):
        a=transition(transition(self.base,self.d),self.i)
        b=transition(transition(self.base,self.i),self.d)
        self.assertEqual(a.slots,b.slots)
        self.assertEqual(snapshot(a)['active_ids'],['109','110B','111'])
        self.assertEqual(a.applied,('d','i'))
        self.assertEqual(b.applied,('i','d'))
    def test_mutant(self):
        with self.assertRaisesRegex(TransitionError,'anchor_slot_missing'):
            transition(transition(self.base,self.d,destructive_mutant=True),self.i)
    def test_replacement_history(self):
        s=transition(self.base,Operation('r','53','replace','110A'))
        self.assertEqual(s.slots[1].versions[-1],Version('r',True))
        self.assertEqual(s.slots[1].ident,'110A')
    def test_no_reuse_of_tombstone(self):
        with self.assertRaisesRegex(TransitionError,'target_slot_already_exists'):
            transition(transition(self.base,self.d),Operation('reuse','53','insert','110A','109'))
    def test_delete_twice(self):
        with self.assertRaisesRegex(TransitionError,'target_slot_inactive'):
            transition(transition(self.base,self.d),Operation('dd','53','delete','110A'))
    def test_duplicate_event(self):
        with self.assertRaisesRegex(TransitionError,'event_already_applied'):
            transition(transition(self.base,self.d),self.d)
    def test_principal_scope(self):
        with self.assertRaisesRegex(TransitionError,'principal_scope_mismatch'):
            transition(self.base,replace(self.d,principal='378'))
    def test_missing_anchor(self):
        with self.assertRaisesRegex(TransitionError,'anchor_slot_missing'):
            transition(self.base,replace(self.i,after='900'))
    def test_strict_unknown(self):
        out=strict_replay(self.base,[self.d],[Scheduled('d',None,None,None)],date(2026,1,1))
        self.assertEqual(out['reason'],'unknown_commencement_or_jurisdiction')
        self.assertNotIn('state',out)
    def test_schedule_temporal_and_jurisdiction(self):
        d=date(2000,1,1); later=date(2001,1,1)
        s=[Scheduled('d',d,'synthetic','fixture'),Scheduled('i',later,'synthetic','fixture')]
        out=strict_replay(self.base,[self.d,self.i],s,d)
        self.assertEqual(out['future_events'],['i'])
        self.assertEqual(out['state']['active_ids'],['109','111'])
        self.assertEqual(strict_replay(self.base,[self.d,self.i],s,later)['state']['active_ids'],['109','110B','111'])
        self.assertEqual(strict_replay(self.base,[self.d,self.i],list(reversed(s)),later)['reason'],'nonchronological_schedule')
        self.assertEqual(strict_replay(self.base,[self.d,self.i],[replace(s[0],jurisdiction='other'),s[1]],later)['reason'],'jurisdiction_mismatch')
        self.assertEqual(strict_replay(self.base,[self.d,self.i],[replace(s[0],synthetic=False),s[1]],later)['reason'],'authoritative_plan_not_supported')
    def test_failed_plan_not_published(self):
        d=date(2000,1,1)
        out=strict_replay(self.base,[self.d,replace(self.i,after='900')],[Scheduled('d',d,'synthetic','fixture'),Scheduled('i',d,'synthetic','fixture')],d)
        self.assertEqual(out['status'],'rejected')
        self.assertNotIn('state',out)
        self.assertEqual(len(out['diagnostic_prefix']),1)
    def test_explicit_partial_order(self):
        actual=[tuple(o.event for o in s) for s in candidate_schedules([self.d,self.i],[('d','i')])]
        self.assertEqual(set(actual),{(),('d',),('i',),('d','i')})
        with self.assertRaisesRegex(ValueError,'Cyclic'):
            list(candidate_schedules([self.d,self.i],[('d','i'),('i','d')]))
    def test_same_anchor_noncommutative(self):
        j=replace(self.i,event='j',target='110C')
        a=transition(transition(self.base,self.i),j)
        b=transition(transition(self.base,j),self.i)
        self.assertNotEqual(a.slots,b.slots)
    def test_exhaustive_oracle(self):
        r=experiment([self.d,self.i])
        self.assertEqual(r['counts']['initial_states'],13)
        self.assertEqual(r['counts']['scenario_count'],65)
        self.assertGreater(r['counts']['mutant_false_rejections'],0)
        self.assertEqual(r['counts']['oracle_disagreements'],0)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path)
    p.add_argument('--context',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=['amendment_replay_v31.py'],verbosity=2)
    elif not a.corpus or not a.context or not a.output:
        p.error('supply corpus, --context, --output or --self-test')
    else:
        run(a.corpus,a.context,a.output)
