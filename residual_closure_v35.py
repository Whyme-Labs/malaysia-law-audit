#!/usr/bin/env python3
"""v0.35: reviewed external residual insertions; immutable atomic groups.
The external evidence is manual metadata. Offline CI does not authenticate PDFs.
"""
from __future__ import annotations
import argparse
import itertools
import json
import re
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from reference_spans import ROOT, PIN, git, require, sha256, canonical
from reference_context_v30 import Sources
from amendment_replay_v31 import (Operation, State, Slot, Version, TransitionError,
    validate_state, validate_op, initial_state, transition, snapshot)
from reprint_checkpoints_v34 import calendar_value, validate_observation

def check_source(s):
    require(s['principal']=='53' and s['image_reviewed'] is True,'External scope or review missing')
    require(s['url'].startswith('https://lom.agc.gov.my/'),'Unexpected external host')
    require(s['byte_hash'] is None and 'not authenticated' in s['authority'],'Authority promotion')
    require(s['publication_page']==2 and s['section']>0 and bool(s['operation_pages']),'Missing operation anchors')
    require(all(type(p) is int and p>0 for p in s['operation_pages']),'Invalid page')
    c=s['commencement']; l=c['label']
    require(c['section']==3 and c['subsection']>0 and c['page']>0,'Missing commencement anchor')
    pub=date.fromisoformat(s['published']);assent=date.fromisoformat(s['royal_assent'])
    require(assent<=pub,'Publication chronology drift')
    require(l['axis'] in {'calendar','assessment_year'} and type(l['deemed']) is bool and l['end'] is None,'Unsupported label')
    if l['axis']=='calendar':
        require(l['form']=='date_from','Invalid calendar form')
        delta=(date.fromisoformat(l['start'])-pub).days
        return {'label_axis':'calendar','start_minus_publication_days':delta,
                'starts_before_publication':delta<0,'deemed':l['deemed']}
    require(l['form']=='assessment_year_interval' and type(l['start']) is int,'Invalid assessment-year form')
    return {'label_axis':'assessment_year','start_minus_publication_days':None,
            'starts_before_publication':None,'deemed':l['deemed']}

def external_group(e):
    s=e['source']; check_source(s)
    require(e['id']==f"act{s['act']}_s{s['section']}",'Source identity drift')
    ts=e['targets'];anchor=e['after']
    require(bool(ts) and len(ts)==len(set(ts)) and anchor not in ts,'Invalid ordered block')
    event='external:'+sha256(canonical([s['act'],s['section'],s['url'],e['id'],anchor,ts]))
    return {'event':event,'kind':'insert_block','targets':ts,'after':anchor,'principal':'53',
            'label':s['commencement']['label'],'source':s,'evidence_id':e['id'],'provenance':'external_page_observation'}

def validate_group(g):
    require(g['principal']=='53' and isinstance(g['event'],str) and g['event'],'Invalid group identity')
    require(g['kind'] in {'insert_block','delete','replace'},'Unsupported edit group')
    ts=g['targets']
    require(isinstance(ts,list) and ts and len(set(ts))==len(ts),'Duplicate or empty group target')
    if g['kind']=='insert_block':
        require(g['after'] not in ts and isinstance(g['after'],str),'Invalid block anchor')
        previous=g['after']
        for i,t in enumerate(ts):
            validate_op(Operation(g['event']+':'+str(i),'53','insert',t,previous))
            previous=t
    else:
        require(len(ts)==1 and g['after'] is None,'Invalid singleton edit')
        validate_op(Operation(g['event'],'53',g['kind'],ts[0]))

def pinned_group(o,r,b):
    require(o['event']==r['operation_id']==b['operation_id'] and r['principal_act']=='53','Pinned operation identity drift')
    require(o['kind']==r['operation'] and o['target']==r['target'] and o['after']==r.get('after'),'Pinned operation shape drift')
    require(o['source']==r['source'] and o['label']==b['label'] and not b['legal_replay_eligible'],'Pinned evidence drift')
    require(r['commencement']=='unverified' and not r['ir_eligible'],'Pinned legal promotion')
    return {'event':o['event'],'kind':'insert_block' if o['kind']=='insert' else o['kind'],
            'targets':[o['target']],'after':o['after'],'principal':'53','label':o['label'],
            'source':o['source'],'provenance':'pinned_corpus'}

def step(state,g):
    """An immutable transactional insertion block. No sub-operation is visible on failure."""
    validate_state(state);validate_group(g)
    if state.principal!=g['principal']:raise TransitionError('principal_scope_mismatch')
    if g['event'] in state.applied:raise TransitionError('event_already_applied')
    if g['kind']!='insert_block':
        return transition(state,Operation(g['event'],g['principal'],g['kind'],g['targets'][0]))
    slots=list(state.slots);ix={s.ident:i for i,s in enumerate(slots)}
    if any(t in ix for t in g['targets']):raise TransitionError('target_slot_already_exists')
    if g['after'] not in ix:raise TransitionError('anchor_slot_missing')
    p=ix[g['after']]+1
    # All targets share the source event, not fictitious sequential amendment events.
    slots[p:p]=[Slot(t,(Version(g['event'],True),)) for t in g['targets']]
    out=State(state.principal,state.jurisdiction,tuple(slots),state.applied+(g['event'],))
    validate_state(out);return out

def actual_trace(initial,groups):
    s=initial;trace=[]
    for g in groups:
        try:
            s=step(s,g);trace.append(('ok',snapshot(s)))
        except TransitionError as e:
            trace.append(('rejected',str(e),snapshot(s)));break
    return trace

def independent_oracle(initial,groups):
    # Separate dictionary journal and ordered vector implementation.
    keys=[s.ident for s in initial.slots]
    journal={s.ident:[[v.event,v.active] for v in s.versions] for s in initial.slots}
    events=list(initial.applied)
    def state():
        return {'principal':initial.principal,'jurisdiction':initial.jurisdiction,
                'slots':[{'id':k,'versions':[v.copy() for v in journal[k]]} for k in keys],
                'active_ids':[k for k in keys if journal[k][-1][1]],'applied':events.copy()}
    trace=[]
    for g in groups:
        err=None; event=g['event'];ts=g['targets']
        if g['principal']!=initial.principal:err='principal_scope_mismatch'
        elif event in events:err='event_already_applied'
        elif g['kind']=='insert_block':
            if set(ts)&set(journal):err='target_slot_already_exists'
            elif g['after'] not in journal:err='anchor_slot_missing'
            else:
                new=[]
                for k in keys:
                    new.append(k)
                    if k==g['after']:new.extend(ts)
                keys=new
                for k in ts:journal[k]=[[event,True]]
        else:
            k=ts[0]
            if k not in journal:err='target_slot_missing'
            elif not journal[k][-1][1]:err='target_slot_inactive'
            else:journal[k].append([event,g['kind']=='replace'])
        if err:
            trace.append(('rejected',err,state()));break
        events.append(event);trace.append(('ok',state()))
    return trace

def run_window(w,groups,pre,post):
    require(pre<post and len(groups)<=6 and len({g['event'] for g in groups})==len(groups),'Unsupported window')
    before=w['before_slots'];after=w['after_slots']
    require(before[0]==after[0] and before[-1]==after[-1],'Boundary drift')
    ids={s[0] for s in before};ts=[x for g in groups for x in g['targets']]
    require(not ({before[0][0],before[-1][0]}&set(ts)),'Boundary edit')
    require(all(g['kind']!='insert_block' or g['after'] in ids|set(ts) for g in groups),'Anchor outside local interval')
    dates={g['event']:calendar_value(g['label']) for g in groups}
    require(all(d is None or pre<d<=post for d in dates.values()),'Calendar label outside checkpoint bracket')
    edges={(a,b) for a,b in itertools.permutations(dates,2) if dates[a] is not None and dates[b] is not None and dates[a]<dates[b]}
    initial=initial_state('53',[(x[0],x[1]) for x in before])
    trials=[]
    for gs in itertools.permutations(groups):
        order=[g['event'] for g in gs];pos={x:i for i,x in enumerate(order)}
        permitted=all(pos[a]<pos[b] for a,b in edges)
        trace=actual_trace(initial,gs);expected=independent_oracle(initial,gs)
        require(trace==expected,'Independent group journal disagrees')
        ok=bool(trace) and trace[-1][0]=='ok'
        actual=[[s['id'],s['versions'][-1][1]] for s in trace[-1][1]['slots']] if ok else None
        trials.append({'order':order,'permitted_calendar_labels':permitted,'success':ok,'slots':actual,
                       'full_match':ok and actual==after,'trace':trace})
    good=[x for x in trials if x['permitted_calendar_labels'] and x['full_match']]
    return {'id':w['id'],'before_slots':before,'after_slots':after,'groups':groups,'trials':trials,
            'calendar_label_edges':[list(e) for e in sorted(edges)],'matching_permitted_orders':len(good),
            'full_interval_match_exists':bool(good),'residuals':[[x[0],x[1]] for x in after if x[0] not in ids|set(ts)],
            'legal_replay_eligible':False}

def corpus_coverage(sources,acts):
    # Full tracked tree, not a truncated remote API listing. Name-level coverage only.
    out={}
    for a in sorted(acts):
        paths=sorted({ '/'.join(p.split('/')[:3]) for p in sources.blobs
                       if re.match(r'^acts/\d+/'+re.escape(a)+r'(?:-|/)',p,re.I)})
        out[a]={'matching_instrument_paths':paths,'status':'folder_present' if paths else 'no_numbered_folder_in_pinned_tree'}
    return out

def lean_source(results):
    # Independent Lean ordered-block splice; uses source-group order, not expanded single edits.
    base=(ROOT/'formal/AmendmentInteractionModel.lean').read_text()
    out=[base,'','namespace AmendmentInteraction','',
         'inductive GroupEdit where','  | insertBlock (anchor : Nat) (targets : List Nat) (event : Nat)',
         '  | single (edit : Edit)','',
         'def insertBlockAt (anchor : Nat) (fresh : List Slot) : List Slot → Option (List Slot)',
         '  | [] => none',
         '  | x :: xs => if x.id == anchor then some (x :: (fresh ++ xs))',
         '    else (insertBlockAt anchor fresh xs).map (fun ys => x :: ys)','',
         'def distinctIds : List Nat → Bool',
         '  | [] => true',
         '  | x :: xs => !xs.contains x && distinctIds xs','',
         'def groupStep (g : GroupEdit) (xs : List Slot) : Option (List Slot) :=',
         '  match g with',
         '  | .single e => step e xs',
         '  | .insertBlock anchor targets event =>',
         '    if targets.isEmpty || !distinctIds targets || targets.contains anchor || targets.any (fun t => xs.any (fun s => s.id == t)) then none',
         '    else insertBlockAt anchor (targets.map (fun t => {id := t, active := true, lastEvent := event})) xs','',
         'def runGroups (es : List GroupEdit) (xs : List Slot) : Option (List Slot) :=',
         '  es.foldl (fun s e => s.bind (groupStep e)) (some xs)',
         'def groupView (xs : List Slot) : List (Nat × Bool) :=',
         '  xs.map (fun s => (s.id,s.active))','',
         'theorem block_order : (groupStep (.insertBlock 1 [2,3] 1) (initial [(1,true),(4,true)])).map groupView = some [(1,true),(2,true),(3,true),(4,true)] := by decide',
         'theorem block_collision_rejected : groupStep (.insertBlock 1 [2,3] 1) (initial [(1,true),(3,false)]) = none := by decide',
         'theorem block_duplicate_rejected : groupStep (.insertBlock 1 [2,2] 1) (initial [(1,true)]) = none := by decide',
         'theorem block_missing_anchor_rejected : groupStep (.insertBlock 1 [2,3] 1) (initial [(4,true)]) = none := by decide',
         'theorem same_anchor_mutant_reverses : (run2 (.insert 2 1 1) (.insert 3 1 2) (initial [(1,true),(4,true)])).map groupView ≠ some [(1,true),(2,true),(3,true),(4,true)] := by decide','']
    for i,r in enumerate(results):
        ids=sorted({s[0] for s in r['before_slots']+r['after_slots']}|{x for g in r['groups'] for x in g['targets']})
        nums={s:j+1 for j,s in enumerate(ids)}
        em={g['event']:j+1 for j,g in enumerate(r['groups'])}; by={g['event']:g for g in r['groups']}
        def key(xs):return '['+', '.join(f'({nums[s]}, {str(v).lower()})' for s,v in xs)+']'
        def expr(g):
            n=em[g['event']]
            if g['kind']=='insert_block':
                return f'.insertBlock {nums[g["after"]]} ['+', '.join(str(nums[x]) for x in g['targets'])+f'] {n}'
            return f'.single (.{g["kind"]} {nums[g["targets"][0]]} {n})'
        out.append(f'def start{i} : List Slot := initial {key(r["before_slots"])}')
        for j,t in enumerate(r['trials']):
            seq='['+', '.join(expr(by[x]) for x in t['order'])+']'
            pred='none' if not t['success'] else 'some '+key(t['slots'])
            out.append(f'theorem groupTrial{i}_{j} : (runGroups {seq} start{i}).map groupView = {pred} := by decide')
            if t['full_match'] and t['permitted_calendar_labels']:
                out.append(f'theorem observedMatch{i}_{j} : (runGroups {seq} start{i}).map groupView = some {key(r["after_slots"])} := by decide')
    out.append('end AmendmentInteraction')
    return '\n'.join(out)+'\n'

def run(corpus,context_path,comm_path,check_path,external_path,output,lean):
    sources=Sources(corpus);rev=git(ROOT,'rev-parse','HEAD')
    raws=[p.read_bytes() for p in (context_path,comm_path,check_path,external_path)]
    ctx,comm,check,m=map(json.loads,raws)
    require([x['version'] for x in (ctx,comm,check,m)]==['v0.30','v0.32','v0.34','v0.35'],'Version mismatch')
    require(all(x['corpus_revision']==PIN for x in (ctx,comm,check,m)) and all(x['research_revision']==rev for x in (ctx,comm,check)),'Revision mismatch')
    require(comm['context_sha256']==sha256(raws[0]) and check['inputs']['context_sha256']==sha256(raws[0]) and check['inputs']['commencement_sha256']==sha256(raws[1]),'Input hash mismatch')
    require(check['inputs']['observations_sha256']==sha256((ROOT/'formal/reprint-checkpoints-v34.json').read_bytes()),'Checkpoint manifest drift')
    require(check['counts']['full_interval_matches']==4 and check['counts']['unmodelled_post_slots']==4,'Frozen v0.34 count drift')
    records={r['operation_id']:r for r in ctx['operation_candidates']}
    bindings={r['operation_id']:r for r in comm['bindings']}
    require(len(records)==len(bindings)==84 and set(records)==set(bindings),'Pinned inventory drift')
    external={}; evidence=[]
    for e in m['groups']:
        g=external_group(e);validate_group(g)
        require(g['event'] not in records and g['event'] not in external,'Duplicate external identity')
        external[g['event']]=(e['window'],g)
        evidence.append({'id':e['id'],'source':e['source'],'date_observation':check_source(e['source'])})
    require(len(external)==3,'External group count drift')
    content=[]
    for c in m['content_only']:
        require(c['operation']=='subsection_word_substitution' and c['structural_replay_eligible'] is False and c['legal_status']=='independent_review_pending','Content promotion')
        meta=check_source(c['source'])
        require(c['target']=='110C' and c['subsection']=='1' and meta['starts_before_publication'] and meta['deemed'],'Retroactivity cue drift')
        content.append({**c,'date_observation':meta,'structural_insertion_axis':'assessment_year',
                        'cross_axis_comparison':'incomparable_temporal_axes','legal_effect':'unresolved'})
    results=[]; recovered=set()
    for w in check['results']:
        pre=validate_observation(check['observations'][w['before']],check['documents'])
        post=validate_observation(check['observations'][w['after']],check['documents'])
        require(check['observations'][w['before']]['slots']==w['before_slots'] and check['observations'][w['after']]['slots']==w['after_slots'],'Observation drift')
        gs=[pinned_group(o,records[o['event']],bindings[o['event']]) for o in w['operations']]
        added=[g for win,g in external.values() if win==w['id']]
        target_list=[x for g in added for x in g['targets']]
        require(Counter(target_list)==Counter(x[0] for x in w['unmodelled_post_slots']),'Residual-to-source conservation failed')
        require(all(x[1] for x in w['unmodelled_post_slots']),'Inactive residual requires separate modeling')
        for g in added:
            require(date.fromisoformat(pre['as_at'])<date.fromisoformat(g['source']['published'])<=date.fromisoformat(post['as_at']),'Publication outside checkpoint bracket')
            recovered.update((w['id'],x) for x in g['targets'])
        result=run_window(w,gs+added,date.fromisoformat(pre['as_at']),date.fromisoformat(post['as_at']))
        require(result['full_interval_match_exists'] and not result['residuals'],'Augmented interval mismatch: '+w['id'])
        result['prior_v34_full_match']=w['full_interval_match_exists']
        results.append(result)
    require(len(results)==6 and len(recovered)==4,'Window or residual conservation')
    require({(w['id'],x[0]) for w in check['results'] for x in w['unmodelled_post_slots']}==recovered,'Residual coverage mismatch')
    text=lean_source(results)
    counts={'windows':len(results),'full_interval_matches':sum(r['full_interval_match_exists'] for r in results),
            'prior_full_interval_matches':4,'source_groups_added':len(external),'residual_slots_recovered':len(recovered),
            'remaining_residuals':sum(len(r['residuals']) for r in results),
            'group_order_trials':sum(len(r['trials']) for r in results),
            'permitted_matching_orders':sum(r['matching_permitted_orders'] for r in results),
            'oracle_disagreements':0,'new_lean_theorems':text.count('theorem '),
            'legal_replays_eligible':0}
    coverage=corpus_coverage(sources,{e['source']['act'] for e in m['groups']+m['content_only']})
    report={'version':'v0.35','corpus_revision':PIN,'research_revision':rev,
            'inputs':dict(zip(('context','commencement','checkpoint','external_observations'),map(sha256,raws))),
            'scope':'Local arrangement closure under observed edit groups only; no operative text or authoritative historical reconstruction.',
            'external_pdf_byte_verification':'not_performed_by_offline_gate','counts':counts,
            'external_evidence':evidence,'content_only_observations':content,'pinned_folder_coverage':coverage,'windows':results}
    require(output.resolve()!=lean.resolve(),'Output collision')
    for p in (output,lean):
        require(not p.exists() and p.resolve()!=sources.root and sources.root not in p.resolve().parents,'Unsafe output')
    with output.open('x',encoding='utf-8') as f:f.write(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    with lean.open('x',encoding='utf-8') as f:f.write(text)
    print(json.dumps({'counts':counts,'coverage':coverage,
                      'windows':[{'id':r['id'],'before_full':r['prior_v34_full_match'],'after_full':r['full_interval_match_exists'],
                                  'trials':len(r['trials']),'permitted_matches':r['matching_permitted_orders']} for r in results],
                      'date_observations':[{ 'id':x['id'],**x['date_observation']} for x in evidence+content],
                      'report_sha256':sha256(output.read_bytes()),'lean_sha256':sha256(lean.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def setUp(self):
        self.g={'event':'g','principal':'53','kind':'insert_block','targets':['2','3'],'after':'1','label':None}
        self.s=initial_state('53',[('1',True),('4',True)])
    def test_block(self):
        s=step(self.s,self.g)
        self.assertEqual([x.ident for x in s.slots],['1','2','3','4'])
        self.assertEqual(s.applied,('g',))
        self.assertEqual(s.slots[1].versions,s.slots[2].versions)
        self.assertEqual(actual_trace(self.s,[self.g]),independent_oracle(self.s,[self.g]))
    def test_collision_rollback(self):
        s=initial_state('53',[('1',True),('3',False)])
        before=snapshot(s)
        with self.assertRaisesRegex(TransitionError,'target_slot_already_exists'):step(s,self.g)
        self.assertEqual(snapshot(s),before)
        self.assertEqual(actual_trace(s,[self.g]),independent_oracle(s,[self.g]))
    def test_duplicate_target(self):
        with self.assertRaises(ValueError):step(self.s,{**self.g,'targets':['2','2']})
    def test_duplicate_event(self):
        with self.assertRaisesRegex(TransitionError,'event_already_applied'):step(step(self.s,self.g),self.g)
    def test_missing_anchor(self):
        s=initial_state('53',[('4',True)])
        self.assertEqual(actual_trace(s,[self.g]),independent_oracle(s,[self.g]))
        self.assertEqual(actual_trace(s,[self.g])[0][1],'anchor_slot_missing')
    def test_tombstone_anchor(self):
        s=initial_state('53',[('1',False),('4',True)])
        self.assertEqual(actual_trace(s,[self.g]),independent_oracle(s,[self.g]))
        self.assertEqual([x.ident for x in step(s,self.g).slots],['1','2','3','4'])
    def test_same_anchor_mutant(self):
        a=transition(self.s,Operation('a','53','insert','2','1'))
        b=transition(a,Operation('b','53','insert','3','1'))
        self.assertNotEqual([x.ident for x in b.slots],[x.ident for x in step(self.s,self.g).slots])
    def test_scope(self):
        s=initial_state('169',[('1',True)])
        self.assertEqual(actual_trace(s,[self.g]),independent_oracle(s,[self.g]))
        self.assertEqual(actual_trace(s,[self.g])[0][1],'principal_scope_mismatch')
    def test_lean_generation(self):
        self.assertIn('same_anchor_mutant_reverses',lean_source([]))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path);p.add_argument('--context',type=Path);p.add_argument('--commencement',type=Path)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--external',type=Path,default=ROOT/'formal/residual-sources-v35.json')
    p.add_argument('--output',type=Path);p.add_argument('--lean',type=Path);p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:unittest.main(argv=['residual_closure_v35.py'],verbosity=2)
    elif not all((a.corpus,a.context,a.commencement,a.checkpoint,a.output,a.lean)):p.error('supply corpus and all paths or --self-test')
    else:run(a.corpus,a.context,a.commencement,a.checkpoint,a.external,a.output,a.lean)
