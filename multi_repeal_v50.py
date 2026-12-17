#!/usr/bin/env python3
"""Extend the dated repeal pilot with Act 125; preserve Act 139 witnesses.

Calendar comparison is not legal interpretation. Specific/general savings,
replacement mapping, source currency and authoritative text remain unverified.
"""
from __future__ import annotations
import argparse
import json
import re
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from reference_spans import ROOT,PIN,canonical,git,require,sha256
from reference_context_v30 import Sources
from dvns_audit_v47 import inventory,source_context,span
from dated_repeal_v48 import metadata_dates,SAVING_CUE,scan as scan139,MANIFEST as MANIFEST139

MANIFEST=ROOT/'formal/companies-repeal-evidence-v50.json'
ACT='125'
REPEAL=date(2017,1,31)
TITLE=r'(?:Companies Act,?\s+1965|Akta Syarikat\s+1965)'
MENTION=re.compile(r'\b(?:(?P<title>'+TITLE+r')\b(?:\s*\[(?:Act|Akta)\s+(?P<id>\d+)\])?|(?P<number>(?:Act|Akta)\s+125)\b)',re.I)

def timing(metadata,repeal=REPEAL):
    if metadata['date'] is None:return 'source_date_unknown'
    return 'source_metadata_before_repeal' if date.fromisoformat(metadata['date'])<repeal else 'source_metadata_on_or_after_repeal'

def classify(context,folder,target_folders,successor,metadata,conflict):
    if conflict:return 'title_number_disagree'
    if folder in target_folders:return 'same_instrument'
    if folder==successor:return 'repeal_instrument_context'
    if context!='unreviewed_provision_text':return 'context_deferred'
    return {'source_metadata_before_repeal':'historical_source_metadata_review',
            'source_metadata_on_or_after_repeal':'post_repeal_source_metadata_review',
            'source_date_unknown':'source_date_unknown_review'}[timing(metadata)]

def check_registry(sources,m):
    require(m['version']=='v0.50' and m['corpus_revision']==PIN,'registry pin drift')
    require(m['target']['act']==ACT and m['target']['title']=='Companies Act 1965','target identity drift')
    rep=m['repeal'];folder=rep['folder']
    require(rep['act']=='777' and rep['section']=='620(1)' and rep['effective']==REPEAL.isoformat(),'repeal identity drift')
    require(rep['commencement_instrument']=='P.U. (B) 50/2017' and rep['gazette_date']=='2017-01-26','notification drift')
    require(rep['commencement_exceptions']==['section 241','Division 8 of Part III'] and rep['repeal_location']=='Part V, outside exceptions','exception review missing')
    require(set(m['pinned_files'])=={'README.md','s-001.md','s-620.md'},'pinned files drift')
    got={}
    for p,b in m['pinned_files'].items():
        ls,actual,_=sources.get(folder+'/'+p)
        require(actual==b,'source drift '+p)
        got[p]=' '.join(' '.join(ls).split())
    require(got['README.md'].startswith('# Companies Act 2016 [Act 777]'),'successor title drift')
    require('date to be appointed' in got['s-001.md'],'commencement clause drift')
    require('620. (1) The Companies Act 1965 is repealed.' in got['s-620.md'],'repeal clause drift')
    require(all(x in got['s-620.md'] for x in ('(2) Notwithstanding subsection (1)','(3) Nothing in the Companies Act 1965','(4) Any right, privilege, obligation or liability')),'specific savings drift')
    require([x['section'] for x in m['savings']]==['620(2)','620(3)','620(4)'],'specific savings manifest drift')
    require(len(m['source_observations'])==2 and all(x['verification']=='page_image_reviewed' and x['pdf_page']>0 for x in m['source_observations']),'manual source observations missing')
    require('Act 388' in m['general_interpretation_gate'],'general savings gate missing')
    return folder

def scan125(sources,m):
    successor=check_registry(sources,m)
    _,files,acts,_,_=inventory(sources)
    target_folders=acts.get(ACT,set())
    meta_cache={};rows=[];seen=set()
    for path,folder,kind in files:
        lines,blob,digest=sources.get(path)
        if folder not in meta_cache:
            readme=sources.get(folder+'/README.md')
            meta_cache[folder]=(metadata_dates(readme[0]) if readme else metadata_dates([]),
                                sources.evidence(folder+'/README.md') if readme else None)
        md,md_source=meta_cache[folder]
        flags=source_context(lines,kind)
        for i,line in enumerate(lines):
            if i==0 and line.startswith('#'):continue
            for hit in MENTION.finditer(line):
                context=flags.get(i,'unreviewed_provision_text')
                conflict=hit['id'] is not None and hit['id']!=ACT
                row={'source_path':path,'source_blob':blob,'source_sha256':digest,'source_class':kind,
                     'line':i+1,'span':span(line,hit.start(),hit.end()),'context':context,
                     'mention_form':'title' if hit['title'] else 'number_only',
                     'explicit_number':hit['id'] or (ACT if hit['number'] else None),
                     'target_act':ACT,'target_repeal_date':REPEAL.isoformat(),
                     'metadata':md,'metadata_source':md_source,'timing':timing(md),
                     'possible_saving_or_historical_cue':bool(SAVING_CUE.search(line)),
                     'review_status':classify(context,folder,target_folders,successor,md,conflict),
                     'savings_applicability':'unverified','legal_status':'independent_review_pending',
                     'legal_replay_eligible':False}
                row['id']=sha256(canonical(row))
                require(row['id'] not in seen,'duplicate identity')
                seen.add(row['id']);rows.append(row)
    control=[r for r in rows if r['source_path']==successor+'/s-620.md' and r['line']==3]
    require(len(control)==1 and control[0]['review_status']=='repeal_instrument_context','repeal-clause negative control')
    summary={'files_screened':len(files),'target_folders_in_pinned_corpus':sorted(target_folders),
             'target_presence':'indexed' if target_folders else 'absent_from_pinned_inventory',
             'mention_occurrences':len(rows),'distinct_source_files':len({r['source_path'] for r in rows}),
             'review_statuses':dict(Counter(r['review_status'] for r in rows)),
             'source_metadata_kinds':dict(Counter(r['metadata']['kind'] for r in rows)),
             'potential_saving_context_mentions':sum(r['possible_saving_or_historical_cue'] for r in rows),
             'source_controls_passed':1,'confirmed_legal_defects':0,'legal_replay_eligible':0}
    return summary,rows

def lean_text(rows):
    out=['-- Calendar-order witnesses about dated source metadata, not legal effect.',
         'namespace MultiRepealV50',
         'def beforeDay (a b : Nat) : Bool := decide (a < b)',
         'theorem registry_size : ([125, 139] : List Nat).length = 2 := by decide',
         'theorem companies_boundary : beforeDay 20170131 20170131 = false := by decide',
         'theorem machinery_boundary : beforeDay 20240601 20240601 = false := by decide']
    proof=[]
    for r in sorted(rows,key=lambda x:x['id']):
        if r['review_status'] not in ('historical_source_metadata_review','post_repeal_source_metadata_review'):continue
        a=int(r['metadata']['date'].replace('-',''));b=int(r['target_repeal_date'].replace('-',''))
        expected=r['timing']=='source_metadata_before_repeal'
        require((a<b)==expected,'date-order disagreement')
        name='w_'+r['id']
        out.append(f'theorem {name} : beforeDay {a} {b} = {str(expected).lower()} := by decide')
        proof.append({'observation_id':r['id'],'theorem':name,'target_act':r['target_act']})
    out+=['end MultiRepealV50','']
    return '\n'.join(out),proof

def replay(corpus,dated,output,lean):
    sources=Sources(corpus);revision=git(ROOT,'rev-parse','HEAD')
    raw48=dated.read_bytes();d48=json.loads(raw48)
    require(d48['version']=='v0.48' and d48['corpus_revision']==PIN and d48['research_revision']==revision,'v48 input pin drift')
    raw139=MANIFEST139.read_bytes()
    m139=json.loads(raw139)
    s139,r139=scan139(sources,m139)
    require(d48['evidence_sha256']==sha256(raw139) and d48['observations']==r139,'Act 139 baseline mismatch')
    require(all(d48['counts'][k]==v for k,v in s139.items()),'Act 139 count drift')
    raw125=MANIFEST.read_bytes();m125=json.loads(raw125)
    s125,r125=scan125(sources,m125)
    rows=r139+r125
    require(len({r['id'] for r in rows})==len(rows),'registry observation collision')
    require(all(r['legal_replay_eligible'] is False for r in rows),'unexpected promotion')
    generated,proof=lean_text(rows)
    counts={'registry_entries':2,'files_screened':s125['files_screened'],
            'mention_occurrences':len(rows),'distinct_source_files':len({r['source_path'] for r in rows}),
            'by_target':{'139':len(r139),'125':len(r125)},
            'review_statuses':dict(Counter(r['review_status'] for r in rows)),
            'timing_witnesses':len(proof),'confirmed_legal_defects':0,'legal_replay_eligible':0}
    report={'version':'v0.50','corpus_revision':PIN,'research_revision':revision,
            'scope':'Two externally evidenced repealed instruments, literal mentions in pinned provision files only.',
            'input_hashes':{'v48':sha256(raw48),'registry139':sha256(raw139),'registry125':sha256(raw125)},
            'counts':counts,'per_target':{'139':s139,'125':s125},
            'registry':{'139':m139,'125':m125},'observations':rows,
            'proof_index':proof,'lean_sha256':sha256(generated.encode())}
    outputs=[output.resolve(),lean.resolve()]
    require(len(set(outputs))==2 and all(not p.exists() and p!=sources.root and sources.root not in p.parents for p in outputs),'unsafe output')
    with outputs[0].open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write('\n')
    with outputs[1].open('x',encoding='utf-8') as f:f.write(generated)
    print(json.dumps({'counts':counts,'companies':s125,'report_sha256':sha256(outputs[0].read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def test_mentions(self):
        h=list(MENTION.finditer('Companies Act 1965 [Act 125] and Act 125'))
        self.assertEqual(len(h),2)
        self.assertEqual(h[0]['id'],'125')
        self.assertIsNone(MENTION.search('Companies Act 2016 [Act 777]'))
        self.assertIsNone(MENTION.search('Act 1250'))
        self.assertEqual(MENTION.search('Akta Syarikat 1965 [Akta 125]')['id'],'125')
        self.assertEqual(MENTION.search('Companies Act 1965 [Act 126]')['id'],'126')
    def test_date(self):
        self.assertEqual(timing({'date':'2017-01-30'}),'source_metadata_before_repeal')
        self.assertEqual(timing({'date':'2017-01-31'}),'source_metadata_on_or_after_repeal')
        self.assertEqual(timing({'date':None}),'source_date_unknown')
    def test_context(self):
        self.assertEqual(classify('unreviewed_provision_text','S',set(),'S',{'date':'2025-01-01'},False),'repeal_instrument_context')
        self.assertEqual(classify('unreviewed_provision_text','T',{'T'},'S',{'date':'2025-01-01'},False),'same_instrument')
        self.assertEqual(classify('amending_instrument_context','T',set(),'S',{'date':'2025-01-01'},False),'context_deferred')
        self.assertEqual(classify('unreviewed_provision_text','T',set(),'S',{'date':'2025-01-01'},True),'title_number_disagree')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('corpus',type=Path,nargs='?')
    p.add_argument('--dated',type=Path);p.add_argument('--output',type=Path);p.add_argument('--lean',type=Path)
    p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__])
    else:
        require(all((a.corpus,a.dated,a.output,a.lean)),'missing inputs')
        replay(a.corpus,a.dated,a.output,a.lean)
