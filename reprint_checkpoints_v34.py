#!/usr/bin/env python3
"""v0.34: observed arrangement checkpoints and conditional projected replay.

External page observations are manually transcribed metadata, not independently
downloaded or authenticated by this offline gate. Legal replay stays blocked.
"""
from __future__ import annotations
import argparse
import itertools
import json
import unittest
from datetime import date
from pathlib import Path
from collections import Counter
from reference_spans import ROOT, PIN, git, require, sha256
from reference_context_v30 import Sources, context_index, operations
from amendment_replay_v31 import Operation, from_record, initial_state, replay_prefix, oracle

def validate_observation(obs, docs):
    require(obs['document'] in docs,'Unknown document')
    doc=docs[obs['document']]
    require(doc['principal']=='53' and doc['page_image_reviewed'] is True,'Unreviewed or out-of-scope checkpoint')
    require(doc['legal_authentication']!='authenticated','Unsupported authority promotion')
    date.fromisoformat(doc['as_at'])
    require(doc['url'].startswith('https://') and doc['cover_page']>0,'Missing provenance')
    require(obs['scope']=='complete_contiguous_arrangement_interval_including_boundaries','Unknown interval coverage')
    require(bool(obs['printed_pages']) and obs['printed_pages']==obs['pdf_pages'] and all(isinstance(x,int) and x>0 for x in obs['pdf_pages']),'Missing page anchor')
    require(len(obs['slots'])>=2 and len({s[0] for s in obs['slots']})==len(obs['slots']),'Duplicate or insufficient observed slots')
    require(all(isinstance(x[0],str) and isinstance(x[1],bool) for x in obs['slots']),'Invalid observed slot')
    return doc

def shape(r):
    return (r['amending_instrument'],r['amending_section'],r['operation'],r['target'],r.get('after'))

def requested(r):
    return (r['instrument'],r['section'],r['kind'],r['target'],r.get('after'))

def select(rows,selector):
    matches=[r for r in rows if shape(r)==requested(selector) and r['principal_act']=='53']
    require(len(matches)==1,'Pinned operation selector mismatch: '+str(requested(selector)))
    return matches[0]

def calendar_value(label):
    # Only a literal calendar-from cue, not a tax year or deeming chronology.
    if label and label['axis']=='calendar' and label['form']=='date_from' and not label['deemed']:
        return date.fromisoformat(label['start'])
    return None

def project(slots,ids=None):
    return [[s['id'],s['versions'][-1][1]] for s in slots if ids is None or s['id'] in ids]

def evaluate(before,after,ops,labels,pre_date,post_date):
    require(pre_date<post_date,'Nonchronological checkpoints')
    require(before[0]==after[0] and before[-1]==after[-1],'Checkpoint boundaries changed')
    require(len({o.event for o in ops})==len(ops),'Repeated selected operation')
    before_ids={s[0] for s in before};after_ids={s[0] for s in after}
    targets={o.target for o in ops}
    require(all(o.principal=='53' for o in ops),'Principal mismatch')
    require(all(o.target not in {before[0][0],before[-1][0]} for o in ops),'Edit touches interval boundary')
    require(all(o.kind!='insert' or o.after in before_ids|targets for o in ops),'Anchor outside interval')
    common=before_ids|targets
    expected=[s for s in after if s[0] in common]
    residual_added=[s for s in after if s[0] not in common]
    dates={o.event:calendar_value(labels[o.event]) for o in ops}
    require(all(d is None or pre_date<d<=post_date for d in dates.values()),'Selected calendar cue outside checkpoint bracket')
    edges={(a.event,b.event) for a,b in itertools.permutations(ops,2) if dates[a.event] is not None and dates[b.event] is not None and dates[a.event]<dates[b.event]}
    state=initial_state('53',[(s[0],s[1]) for s in before])
    trials=[]
    for order in itertools.permutations(ops):
        ids=[o.event for o in order]; positions={x:i for i,x in enumerate(ids)}
        permitted=all(positions[a]<positions[b] for a,b in edges)
        trace=replay_prefix(state,order);expected_trace=oracle(state,order)
        require(trace==expected_trace,'Checkpoint oracle disagreement')
        ok=bool(trace) and trace[-1][0]=='ok'
        actual=project(trace[-1][1]['slots']) if ok else None
        trials.append({'order':ids,'respects_literal_calendar_order':permitted,
                       'success':ok,'projected_match':ok and actual==expected,
                       'full_interval_match':ok and actual==after,'predicted_slots':actual,
                       'rejection':None if ok else trace[-1][1],
                       'trace':trace})
    good=[t for t in trials if t['respects_literal_calendar_order'] and t['projected_match']]
    return {'expected_projection':expected,'unmodelled_post_slots':residual_added,
            'unmodelled_missing_pre_slots':sorted(before_ids-after_ids-targets),
            'calendar_label_edges':[list(x) for x in sorted(edges)],
            'noncalendar_or_unresolved_events':[x for x,d in dates.items() if d is None],
            'trials':trials,'matching_permitted_orders':len(good),
            'full_interval_match_exists':any(t['full_interval_match'] for t in good),
            'classification':'checkpoint_projection_supported' if good else 'checkpoint_projection_mismatch',
            'legal_replay_eligible':False}

def lean_source(results):
    base=(ROOT/'formal/AmendmentInteractionModel.lean').read_text()
    out=[base,'','namespace AmendmentInteraction','',
         'def runList (es : List Edit) (xs : List Slot) : Option (List Slot) :=',
         '  es.foldl (fun s e => s.bind (step e)) (some xs)',
         'def view (xs : List Slot) : List (Nat × Bool) :=',
         '  xs.map (fun s => (s.id, s.active))','']
    for i,r in enumerate(results):
        ids=sorted({s[0] for s in r['before_slots']+r['after_slots']}|{o['target'] for o in r['operations']})
        m={x:j+1 for j,x in enumerate(ids)}
        events={o['event']:j+1 for j,o in enumerate(r['operations'])}
        def key(xs):return '['+', '.join(f'({m[s]}, {str(active).lower()})' for s,active in xs)+']'
        def edit(o):
            if o['kind']=='insert':return f'.insert {m[o["target"]]} {m[o["after"]]} {events[o["event"]]}'
            return f'.{o["kind"]} {m[o["target"]]} {events[o["event"]]}'
        ops={o['event']:o for o in r['operations']}
        out.append(f'def checkpoint{i} : List Slot := initial {key(r["before_slots"])}')
        for j,t in enumerate(r['trials']):
            seq='['+', '.join(edit(ops[x]) for x in t['order'])+']'
            predicted='none' if not t['success'] else f'some {key(t["predicted_slots"])}'
            out.append(f'theorem replay{i}_{j} : (runList {seq} checkpoint{i}).map view = {predicted} := by decide')
            if t['projected_match']:
                out.append(f'theorem projected{i}_{j} : (runList {seq} checkpoint{i}).map view = some {key(r["expected_projection"])} := by decide')
            if t['success'] and r['unmodelled_post_slots']:
                out.append(f'theorem residual{i}_{j} : (runList {seq} checkpoint{i}).map view ≠ some {key(r["after_slots"])} := by decide')
        out.append('')
    out.append('end AmendmentInteraction')
    return '\n'.join(out)+'\n'

def run(corpus,context_path,comm_path,manifest_path,output,lean):
    sources=Sources(corpus); rev=git(ROOT,'rev-parse','HEAD')
    rawc=context_path.read_bytes();rawt=comm_path.read_bytes();rawm=manifest_path.read_bytes()
    ctx,comm,m=map(json.loads,(rawc,rawt,rawm))
    require(ctx['version']=='v0.30' and comm['version']=='v0.32' and m['version']=='v0.34','Version mismatch')
    require(ctx['corpus_revision']==comm['corpus_revision']==m['corpus_revision']==PIN and ctx['research_revision']==comm['research_revision']==rev,'Revision mismatch')
    require(comm['context_sha256']==sha256(rawc),'Context evidence hash mismatch')
    indexes={i:context_index(sources,i) for i in sorted({r['source'].rsplit('/',1)[0] for r in ctx['results']})}
    records=operations(sources,indexes)
    require(records==ctx['operation_candidates'] and len(records)==84,'Pinned operation inventory mismatch')
    bindings={b['operation_id']:b for b in comm['bindings']}
    require(len(bindings)==84 and set(bindings)=={r['operation_id'] for r in records} and all(not b['legal_replay_eligible'] for b in bindings.values()),'Commencement binding drift')
    docs=m['documents']; obs=m['observations'];results=[]
    require(len({f['id'] for f in m['fixtures']})==len(m['fixtures']),'Duplicate fixture')
    for f in m['fixtures']:
        a,b=obs[f['before']],obs[f['after']]
        da,db=validate_observation(a,docs),validate_observation(b,docs)
        pre_date,post_date=map(date.fromisoformat,(da['as_at'],db['as_at']))
        selected=[select(records,x) for x in f['operations']]
        ops=[from_record(r) for r in selected]
        labels={o.event:bindings[o.event]['label'] for o in ops}
        prior=[]
        for p in f['prior_checkpoint_operations']:
            r=select(records,p);o=from_record(r)
            require(o.event not in labels,'Prior operation also selected')
            require([o.target,True] in a['slots'],'Prior operation target not observed in checkpoint')
            val=calendar_value(bindings[o.event]['label'])
            require(val is None or val<=pre_date,'Prior calendar cue after checkpoint')
            prior.append({'operation_id':o.event,'source':r['source'],'target':o.target,
                          'status':'target_already_observed_do_not_reapply','label':bindings[o.event]['label'],
                          'attribution':'prior operation source and observed slot only; version contents not certified'})
        result=evaluate(a['slots'],b['slots'],ops,labels,pre_date,post_date)
        results.append({'id':f['id'],'before':f['before'],'after':f['after'],'before_slots':a['slots'],'after_slots':b['slots'],
                        'operations':[{'event':o.event,'kind':o.kind,'target':o.target,'after':o.after,'source':r['source'],'label':labels[o.event]} for o,r in zip(ops,selected)],
                        'prior_checkpoint_operations':prior,**result})
    # Selected fixtures are fixed, manually observed local intervals, not a random accuracy sample.
    require(len(results)==6,'Fixture count drift')
    require(all(r['matching_permitted_orders']>0 for r in results),'Observed checkpoint projection mismatch')
    by={r['id']:r for r in results}
    require(by['insert_109E_F']['unmodelled_post_slots']==[['109DA',True],['109G',True],['109H',True]],'109 residuals must remain visible')
    require(by['delete_110A_insert_110B']['unmodelled_post_slots']==[['110C',True]],'110 residual must remain visible')
    require(by['delete_110A_insert_110B']['matching_permitted_orders']==2,'Same assessment-year labels cannot impose an order')
    require(by['insert_109E_F']['matching_permitted_orders']==1,'Calendar/anchor chain drift')
    lean_text=lean_source(results)
    counts={'observed_documents':len(docs),'local_observation_intervals':len(obs),
            'checkpoint_windows':len(results),'supported_projected_windows':sum(r['matching_permitted_orders']>0 for r in results),
            'full_interval_matches':sum(r['full_interval_match_exists'] for r in results),
            'selected_unique_operations':len({o['event'] for r in results for o in r['operations']}),
            'prior_checkpoint_occurrences':sum(len(r['prior_checkpoint_operations']) for r in results),
            'order_trials':sum(len(r['trials']) for r in results),
            'permitted_matching_orders':sum(r['matching_permitted_orders'] for r in results),
            'unmodelled_post_slots':sum(len(r['unmodelled_post_slots']) for r in results),
            'oracle_disagreements':0,'generated_lean_theorems':lean_text.count('theorem replay')+lean_text.count('theorem projected')+lean_text.count('theorem residual'),
            'authoritative_replays':0}
    report={'version':'v0.34','corpus_revision':PIN,'research_revision':rev,
            'inputs':{'context_sha256':sha256(rawc),'commencement_sha256':sha256(rawt),'observations_sha256':sha256(rawm)},
            'scope':'Manually image-observed arrangement checkpoints; conditional local slot projection only; not complete historical reconstruction or operative legal certification',
            'external_pdf_byte_verification':'not_performed_by_offline_gate','counts':counts,'documents':docs,'observations':obs,
            'body_observations':m['body_observations'],'results':results}
    require(output.resolve()!=lean.resolve(),'Output collision')
    for p in (output,lean):
        require(not p.exists() and p.resolve()!=sources.root and sources.root not in p.resolve().parents,'Unsafe output')
    with output.open('x',encoding='utf-8') as f:f.write(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    with lean.open('x',encoding='utf-8') as f:f.write(lean_text)
    print(json.dumps({'counts':counts,'windows':[{'id':r['id'],'before_slots':r['before_slots'],'after_slots':r['after_slots'],
                    'predicted_projection':r['expected_projection'],'residuals':r['unmodelled_post_slots'],
                    'matching_permitted_orders':r['matching_permitted_orders'],'full_interval_match_exists':r['full_interval_match_exists']} for r in results],
                    'report_sha256':sha256(output.read_bytes()),'lean_sha256':sha256(lean.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def setUp(self):
        self.a=Operation('a','53','insert','10','9')
        self.b=Operation('b','53','insert','11','10')
        self.pre=date(2006,1,1);self.post=date(2023,11,1)
        self.before=[['9',True],['12',True]]
        self.after=[['9',True],['10',True],['11',True],['12',True]]
        self.labels={'a':{'axis':'calendar','form':'date_from','deemed':False,'start':'2008-01-01'},
                     'b':{'axis':'calendar','form':'date_from','deemed':False,'start':'2009-01-01'}}
    def run_case(self,before=None,after=None,ops=None,labels=None):
        return evaluate(self.before if before is None else before,self.after if after is None else after,
                        [self.a,self.b] if ops is None else ops,self.labels if labels is None else labels,self.pre,self.post)
    def test_chain(self):
        r=self.run_case()
        self.assertEqual(r['matching_permitted_orders'],1)
        self.assertTrue(r['full_interval_match_exists'])
        self.assertEqual(len(r['trials']),2)
        self.assertEqual(r['calendar_label_edges'],[['a','b']])
    def test_residual_is_not_full_match(self):
        r=self.run_case(after=[['9',True],['10',True],['10A',True],['11',True],['12',True]])
        self.assertEqual(r['unmodelled_post_slots'],[['10A',True]])
        self.assertEqual(r['matching_permitted_orders'],1)
        self.assertFalse(r['full_interval_match_exists'])
    def test_changed_active_state_is_mismatch(self):
        r=self.run_case(after=[['9',True],['10',False],['11',True],['12',True]])
        self.assertEqual(r['matching_permitted_orders'],0)
    def test_missing_target_is_mismatch(self):
        r=self.run_case(after=[['9',True],['10',True],['12',True]])
        self.assertEqual(r['matching_permitted_orders'],0)
    def test_assessment_year_no_date_coercion(self):
        a=Operation('a','53','delete','10');b=Operation('b','53','insert','11','10')
        label={'axis':'assessment_year','form':'assessment_year_interval','deemed':False,'start':2008}
        r=self.run_case(before=[['9',True],['10',True],['12',True]],after=[['9',True],['10',False],['11',True],['12',True]],ops=[a,b],labels={'a':label,'b':label})
        self.assertEqual(r['matching_permitted_orders'],2)
        self.assertEqual(r['calendar_label_edges'],[])
        self.assertFalse(r['legal_replay_eligible'])
    def test_outside_date(self):
        with self.assertRaisesRegex(ValueError,'outside checkpoint'):
            self.run_case(labels={**self.labels,'a':{**self.labels['a'],'start':'2005-01-01'}})
    def test_no_anchor_guess(self):
        with self.assertRaisesRegex(ValueError,'Anchor outside'):
            self.run_case(ops=[Operation('a','53','insert','10','8'),self.b])
    def test_boundary_drift(self):
        with self.assertRaisesRegex(ValueError,'boundaries changed'):
            self.run_case(after=[['8',True],*self.after[1:]])
    def test_mutated_prior_slot(self):
        r=self.run_case(before=[['9',True],['10',True],['12',True]])
        self.assertEqual(r['matching_permitted_orders'],0)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path);p.add_argument('--context',type=Path);p.add_argument('--commencement',type=Path)
    p.add_argument('--manifest',type=Path,default=ROOT/'formal/reprint-checkpoints-v34.json')
    p.add_argument('--output',type=Path);p.add_argument('--lean',type=Path);p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:unittest.main(argv=['reprint_checkpoints_v34.py'],verbosity=2)
    elif not all((a.corpus,a.context,a.commencement,a.output,a.lean)):p.error('supply corpus and paths or --self-test')
    else:run(a.corpus,a.context,a.commencement,a.manifest,a.output,a.lean)
