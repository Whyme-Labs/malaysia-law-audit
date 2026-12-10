#!/usr/bin/env python3
"""v0.32: source-pinned, typed commencement evidence (not legal commencement).
No assessment-year/calendar coercion, document-order inference, or legal replay.
"""
from __future__ import annotations
import argparse
import itertools
import json
import re
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from reference_spans import ROOT, PIN, canonical, git, require, sha256
from reference_context_v30 import Sources, context_index, operations, literal_edges, find_chapter, correct_heading

NUMBER = r'\d+[a-z]*'
ITEM = rf'(?:{NUMBER}(?:\([a-z0-9]+\))*|(?:\([a-z0-9]+\))+)'
LIST = rf'{ITEM}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){ITEM})*'
GROUP = re.compile(r'\b(?P<kind>sections?|paragraphs?|subparagraphs?)\s+(?P<items>'+LIST+r')',re.I)
ONLY_SECTIONS = re.compile(r'sections?\s+(?P<items>'+NUMBER+r'(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)'+NUMBER+r')*)',re.I)
PREDICATE = re.compile(r'\b(?:(?:shall\s+be|is|are|was|were)\s+deemed\s+to\s+have\s+(?:come\s+into\s+(?:operation|force)|(?:had\s+)?effect)|(?:shall\s+)?(?:comes?|come)\s+into\s+(?:operation|force)|(?:shall\s+)?(?:has|have)\s+effect)\s+',re.I)
MONTHS = {x.lower():i for i,x in enumerate(('January','February','March','April','May','June','July','August','September','October','November','December'),1)}
DAY = r'\d{1,2}\s+[A-Za-z]+\s+\d{4}'
JURISDICTION = re.compile(r'\b(?:States?|Federal Territories|Sabah|Sarawak|Labuan|Peninsular Malaysia|different dates|appointed by|notification in the Gazette)\b',re.I)

def norm(s):
    return ' '.join(s.split())

def calendar(s):
    d,m,y=s.split()
    return date(int(y),MONTHS[m.lower()],int(d)).isoformat()

def year(y):
    y=int(y)
    if not 1900<=y<=2200:
        raise ValueError('year outside supported domain')
    return y

def label(axis,start,end,form,deemed=False):
    return {'axis':axis,'start':start,'end':end,'form':form,'deemed':deemed}

def parse_time(predicate,tail):
    """Closed suffix grammar. Unknown calendar/date form remains unresolved."""
    tail=norm(tail).rstrip('.;:').strip()
    deemed=bool(re.search(r'\bdeemed\b',predicate,re.I))
    try:
        m=re.fullmatch(r'(?:on|from)\s+('+DAY+r')(?:\s+(?:to|until)\s+('+DAY+r'))?',tail,re.I)
        if m:
            start=calendar(m[1]);end=calendar(m[2]) if m[2] else None
            if end is not None and end<start:return None
            return label('calendar',start,end,'date_range' if end else 'date_from',deemed)
        m=re.fullmatch(r'(?:for|from)\s+the year of assessment\s+(\d{4})(?:\s+(?:until|to)\s+(?:the year of assessment\s+)?(\d{4})|\s+and\s+(\d{4})|\s+and subsequent years(?: of assessment)?)?',tail,re.I)
        if m:
            start=year(m[1]);end=year(m[2] or m[3]) if (m[2] or m[3]) else (None if 'subsequent' in tail.lower() else start)
            # A nonconsecutive pair is not an interval.
            if m[3] and end!=start+1:return None
            if end is not None and end<start:return None
            return label('assessment_year',start,end,'assessment_year_interval',deemed)
        m=re.fullmatch(r'for the Financial Year beginning on or after\s+('+DAY+r')\s+and subsequent Financial Years',tail,re.I)
        if m:return label('financial_year_start',calendar(m[1]),None,'financial_year_start_from',deemed)
        if re.fullmatch(r'(?:on|upon)\s+the coming into (?:operation|force) of this Act',tail,re.I):
            return label('act_commencement',None,None,'relative_act_event',deemed)
    except (ValueError,KeyError):
        return None
    return None

def clauses(lines):
    """Keep line bounds; split numbered subsections, provisos and obvious trailing headings.
    Any nonempty unsupported block remains visible rather than dropped."""
    blocks=[]; current=[]; start=None; end=None; number=None
    def flush():
        if current:
            blocks.append({'subsection':number,'start_line':start,'end_line':end,'text':norm(' '.join(current))})
    for i,line in enumerate(lines[1:],2):
        s=line.strip()
        if not s:continue
        m=re.match(r'^(?:\d+\.\s*)?\((\d+)\)\s*(.*)$',s)
        n=re.match(r'^(\d+)\.\s+(.*)$',s)
        separate=bool(m or n or re.match(r'^(?:Provided that\b|Amendment of section\b|New section\b|Deletion of section\b)',s,re.I))
        if separate:
            flush();current=[];start=i;number=m[1] if m else None
            s=m[2] if m else n[2] if n else s
        if start is None:start=i
        current.append(s);end=i
    flush()
    return blocks

def ids_only(s):
    m=ONLY_SECTIONS.fullmatch(s.strip())
    return [x.upper() for x in re.findall(NUMBER,m['items'],re.I)] if m else None

def selector(prefix):
    """Whole-section selection only for explicit unqualified groups.
    A mixed list is a lexical hypothesis; qualified groups never become
    whole-section assignments. Unsupported material is not interpreted."""
    p=prefix.strip().rstrip(',').strip()
    if re.fullmatch(r'(?:the provisions of\s+)?this Chapter',p,re.I):
        return {'mode':'chapter','whole':[],'partial':[],'excluded':[],'mixed':False}
    m=re.fullmatch(r'Except for\s+(.+?),\s*(?:the provisions of\s+)?this Chapter',p,re.I)
    if m:
        excl=ids_only(m[1])
        if excl is not None:
            return {'mode':'chapter_except','whole':[],'partial':[],'excluded':excl,'mixed':False}
        return {'mode':'unsupported','whole':[],'partial':[],'excluded':[],'mixed':True}
    direct=ids_only(p)
    if direct is not None:
        return {'mode':'explicit','whole':direct,'partial':[],'excluded':[],'mixed':False}
    groups=list(GROUP.finditer(p))
    whole=[];partial=[]
    for i,g in enumerate(groups):
        before=p[:g.start()]
        after=p[g.end():groups[i+1].start() if i+1<len(groups) else len(p)]
        # Only numeric roots at the beginning of a list item (not nested numbers).
        vals=[]
        for token in re.finditer(r'(?:^|,\s*|\band\s+)\s*('+NUMBER+r')(?:\([a-z0-9]+\))*',g['items'],re.I):
            vals.append(token[1].upper())
        pure=ids_only(g[0])
        attached=bool(re.search(r'\b(?:in relation to|in respect of|of the|under|referred to in)\s*$',before,re.I))
        boundary=not before.strip() or bool(re.search(r'(?:,|\band)\s*$',before,re.I))
        clean_suffix=bool(re.fullmatch(r'\s*(?:,\s*)?(?:and\s*)?',after,re.I))
        if pure is not None and not attached and boundary and clean_suffix:
            whole.extend(pure)
        else:
            partial.extend(vals)
    return {'mode':'explicit' if whole else 'unsupported','whole':whole,'partial':partial,'excluded':[],'mixed':True}

def parse_statement(block):
    text=block['text']
    meta={k:block[k] for k in ('subsection','start_line','end_line')}
    matches=list(PREDICATE.finditer(text))
    if len(matches)!=1:
        return {**meta,'status':'unsupported_predicate','selector':selector(text),'label':None}
    m=matches[0]
    selection=selector(text[:m.start()])
    time=parse_time(m[0],text[m.end():])
    # A territorial or appointed-date modifier is deliberately not interpreted.
    status='candidate' if time and selection['mode']!='unsupported' and not JURISDICTION.search(text) else 'unsupported_scope_or_time'
    return {**meta,'status':status,'selector':selection,'label':time,
            'proviso_or_continuation_possible':text.endswith(':'),'review_required':True}

def parse_chapter(lines):
    return [parse_statement(b) for b in clauses(lines)]

def bind_section(statements,section):
    section=str(section).upper()
    direct=[]; partial=[]; excluded=[];unsupported=[]
    for i,s in enumerate(statements):
        sel=s['selector']
        if section in sel['partial']:partial.append(i)
        if section in sel['excluded']:excluded.append(i)
        hit=(section in sel['whole'] or sel['mode']=='chapter' or
             (sel['mode']=='chapter_except' and section not in sel['excluded']))
        if s['status']!='candidate':
            unsupported.append(i)
            if hit and section not in sel['partial']:partial.append(i)
        elif hit:direct.append(i)
    status=('multiple_direct_labels' if len(direct)>1 else
            'direct_label_with_qualified_overlap' if direct and partial else
            'single_text_label_candidate' if direct else
            'qualified_or_partial_only' if partial else
            'no_direct_label')
    return {'status':status,'direct_statement_indexes':direct,'partial_statement_indexes':partial,
            'excluded_statement_indexes':excluded,'unsupported_statement_indexes':unsupported,
            'label':statements[direct[0]]['label'] if status=='single_text_label_candidate' else None,
            'jurisdiction_status':'unverified','authoritative_review':'pending','legal_replay_eligible':False}

def start_relation(a,b,*,same_principal=True,same_instrument=True):
    """Compare literal starting labels, never infer effective legal ordering."""
    if not same_principal or not same_instrument:return 'scope_unaligned'
    if a is None or b is None:return 'unresolved_label'
    if a['axis']!=b['axis']:return 'incomparable_temporal_axes'
    if a['start'] is None or b['start'] is None:return 'relative_event_unresolved'
    return 'same_start_label' if a['start']==b['start'] else 'earlier_start_label' if a['start']<b['start'] else 'later_start_label'

def partition_check(statements):
    """Compare literal excluded/specified identifiers, not legal effect.
    Only one chapter-except clause and whole-section explicit lists supported."""
    defaults=[s for s in statements if s['status']=='candidate' and s['selector']['mode']=='chapter_except']
    if len(defaults)!=1:return None
    if any(s['subsection'] is not None and s['status']!='candidate' for s in statements):return None
    specials=[s for s in statements if s['status']=='candidate' and s['selector']['mode']=='explicit']
    if not specials or any(s['selector']['mixed'] for s in specials):return None
    excluded=defaults[0]['selector']['excluded']
    specified=[i for s in specials for i in s['selector']['whole']]
    return {'excluded_count':len(excluded),'specified_count':len(specified),
            'uncovered':sorted(set(excluded)-set(specified),key=lambda x:(int(re.match(r'\d+',x)[0]),x)),
            'unexpected':sorted(set(specified)-set(excluded),key=lambda x:(int(re.match(r'\d+',x)[0]),x)),
            'duplicate_special_assignments':sorted(k for k,v in Counter(specified).items() if v>1)}

def run(corpus,context_path,replay_path,output):
    sources=Sources(corpus)
    output=output.resolve()
    require(not output.exists() and output!=sources.root and sources.root not in output.parents,'Invalid output')
    ctxraw=context_path.read_bytes();ctx=json.loads(ctxraw)
    replay_raw=replay_path.read_bytes();replay=json.loads(replay_raw)
    rev=git(ROOT,'rev-parse','HEAD')
    require(ctx['version']=='v0.30' and replay['version']=='v0.31' and
            ctx['corpus_revision']==replay['corpus_revision']==PIN and
            ctx['research_revision']==replay['research_revision']==rev and
            replay['input_context_sha256']==sha256(ctxraw),'Upstream evidence mismatch')
    indexes={i:context_index(sources,i) for i in sorted({r['source'].rsplit('/',1)[0] for r in ctx['results']})}
    ops=operations(sources,indexes);edges=literal_edges(ops)
    require(ops==ctx['operation_candidates'] and edges==ctx['literal_dependency_edges'] and len(ops)==84,'Source operation replay mismatch')
    schedules={};bindings=[]
    for o in ops:
        inst=o['amending_instrument'];idx=indexes[inst]
        chapter=find_chapter(idx,o['amending_section'])
        require(chapter and chapter['act']==o['principal_act'],'Operation chapter scope drift')
        path=inst+'/'+chapter['commencement_file']
        if path not in schedules:
            raw=sources.get(path)
            entry=next(e for e in idx['entries'] if e['file']==chapter['commencement_file'])
            require(raw and correct_heading(entry,raw[0]),'Commencement heading drift')
            statements=parse_chapter(raw[0])
            schedules[path]={'source':sources.evidence(path),'principal_act':chapter['act'],
                             'chapter_start':chapter['start'],'chapter_end':chapter['end'],
                             'statements':statements,'literal_partition':partition_check(statements)}
        rec=schedules[path]
        b=bind_section(rec['statements'],o['amending_section'])
        bindings.append({'operation_id':o['operation_id'],'instrument':inst,'amending_section':o['amending_section'],
                         'principal_act':o['principal_act'],'target':o['target'],'operation':o['operation'],
                         'commencement_source':rec['source'],**b})
    by_id={b['operation_id']:b for b in bindings}
    require(len(by_id)==len(ops)==84 and all(not b['legal_replay_eligible'] for b in bindings),'Replay promotion or conservation failure')
    comparisons=[]
    for e in edges:
        a,b=(by_id[e[k]] for k in ('anchor_operation_id','insertion_operation_id'))
        relation=start_relation(a['label'],b['label'],same_principal=a['principal_act']==b['principal_act'],same_instrument=a['instrument']==b['instrument'])
        comparisons.append({'instrument':a['instrument'],'principal':a['principal_act'],
                            'operation_ids':[a['operation_id'],b['operation_id']],
                            'amending_sections':[a['amending_section'],b['amending_section']],
                            'labels':[a['label'],b['label']],'literal_start_relation':relation,
                            'effective_order':'unknown','jurisdiction_status':'unverified'})
    cross=[]
    for e in replay['cross_instrument_interactions']:
        a,b=(by_id[k] for k in e['operation_ids'])
        cross.append({'operation_ids':e['operation_ids'],'labels':[a['label'],b['label']],
                      'literal_start_relation':start_relation(a['label'],b['label'],same_principal=a['principal_act']==b['principal_act'],same_instrument=False),
                      'effective_order':'unknown'})
    # Source-bound challenge expectations independently read from pinned sections:
    # Act 639 s3(1) includes s17 and s19 (YA 2005); Act 683 s3(1)
    # includes s24 and s25 (YA 2008). These are text labels only.
    controls=[]
    for inst,sects,expected in [('acts/2004/639-finance',{17,19},2005),('acts/2007/683-finance',{24,25},2008)]:
        hits=[b for b in bindings if b['instrument']==inst and b['amending_section'] in sects]
        require(len(hits)==2,'Known dependency operation coverage drift')
        for b in hits:
            require(b['label'] and b['label']['axis']=='assessment_year' and b['label']['start']==expected,
                    'Known source assessment-year cue mismatch: '+inst+':'+str(b['amending_section']))
            controls.append({'operation_id':b['operation_id'],'expected_assessment_year':expected,'matched':True})
    # Independent lexical replay of previously investigated Act 293 exclusion
    # discrepancy. The prior English reprint evidence does not establish legal effect.
    p293='acts/1983/293-finance/s-003.md';r293=sources.get(p293)
    require(r293 and r293[1]=='d654b9effc2e4c329e711dc413fb0b44c032ff24','Act 293 source drift')
    a293=partition_check(parse_chapter(r293[0]))
    require(a293 and a293['uncovered']==['22'] and a293['unexpected']==['2'] and
            a293['excluded_count']==a293['specified_count']==18,'Act 293 literal discrepancy regression')
    status=Counter(b['status'] for b in bindings)
    axes=Counter(b['label']['axis'] for b in bindings if b['label'])
    counts={'source_operations':len(bindings),'commencement_files':len(schedules),
            'statement_blocks':sum(len(x['statements']) for x in schedules.values()),
            'parsed_statement_candidates':sum(s['status']=='candidate' for x in schedules.values() for s in x['statements']),
            'single_text_label_candidates':sum(axes.values()),'unresolved_or_qualified_operations':len(bindings)-sum(axes.values()),
            'source_dependency_pair_comparisons':len(comparisons),'cross_instrument_pairs_deferred':len(cross),
            'source_controls_passed':len(controls),'real_replay_eligible':0}
    report={'version':'v0.32','corpus_revision':PIN,'research_revision':rev,
            'context_sha256':sha256(ctxraw),'replay_sha256':sha256(replay_raw),
            'scope':'Lexical commencement evidence only. Calendar, assessment years, financial-year starts and unresolved Act events are separate. No legal order or historical state certified.',
            'counts':counts,'binding_status':dict(sorted(status.items())),'label_axes':dict(sorted(axes.items())),
            'schedules':schedules,'bindings':bindings,'source_dependency_comparisons':comparisons,
            'cross_instrument_comparisons':cross,'source_controls':controls,
            'act293_literal_partition':{'source':sources.evidence(p293),**a293,'legal_status':'independent_review_pending'}}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as f:f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b'\n')
    print(json.dumps({'counts':counts,'binding_status':report['binding_status'],'label_axes':report['label_axes'],
                      'source_dependency_comparisons':comparisons,'act293_literal_partition':a293,
                      'report_sha256':sha256(output.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def statement(self,text):
        return parse_statement({'subsection':'1','start_line':3,'end_line':3,'text':text})
    def test_calendar(self):
        a=self.statement('Sections 2, 3 and 4 shall come into operation on 1 January 2005.')
        self.assertEqual(a['selector']['whole'],['2','3','4'])
        self.assertEqual(a['label']['start'],'2005-01-01')
        self.assertEqual(a['label']['axis'],'calendar')
    def test_assessment(self):
        a=self.statement('Section 2 is deemed to have effect for the year of assessment 2005 and subsequent years of assessment.')
        self.assertEqual(a['label'],label('assessment_year',2005,None,'assessment_year_interval',True))
    def test_deemed_calendar_and_had_effect(self):
        a=self.statement('Section 2 shall be deemed to have come into force on 21 October 1983.')
        b=self.statement('Section 2 is deemed to have had effect for the year of assessment 2005.')
        self.assertTrue(a['label']['deemed'])
        self.assertEqual(a['label']['start'],'1983-10-21')
        self.assertEqual(b['label']['start'],2005)
    def test_partition_refuses_unparsed_numbered_clause(self):
        a=self.statement('Except for sections 4 and 22, the provisions of this Chapter shall have effect for the year of assessment 1984 and subsequent years of assessment.')
        b=self.statement('Sections 4 and 2 come into operation on 21 October 1983.')
        c=self.statement('Section 22 comes into operation on a date appointed by the Minister.')
        self.assertIsNone(partition_check([a,b,c]))
    def test_year_range(self):
        a=self.statement('Section 2 has effect from the year of assessment 2024 until the year of assessment 2026.')
        self.assertEqual(a['label']['end'],2026)
    def test_calendar_range(self):
        a=self.statement('Section 2 has effect from 1 January 2009 to 31 December 2016.')
        self.assertEqual(a['label']['end'],'2016-12-31')
    def test_invalid_date(self):
        self.assertIsNone(self.statement('Section 2 comes into operation on 31 February 2005.')['label'])
    def test_act_event(self):
        a=self.statement('Section 2 shall come into operation on the coming into operation of this Act.')
        self.assertEqual(a['label']['axis'],'act_commencement')
        self.assertIsNone(a['label']['start'])
    def test_mixed(self):
        a=self.statement('Sections 4, 5, and subparagraph 7(b)(ii) and sections 8, 17 and 19 have effect for the year of assessment 2005 and subsequent years of assessment.')
        self.assertEqual(a['selector']['whole'],['4','5','8','17','19'])
        self.assertIn('7',a['selector']['partial'])
    def test_qualified(self):
        a=self.statement('Section 16 in relation to section 82B of the Income Tax Act 1967 has effect for the year of assessment 2025 and subsequent years of assessment.')
        self.assertEqual(a['selector']['whole'],[])
        self.assertIn('16',a['selector']['partial'])
    def test_overlapping_scope(self):
        a=self.statement('Sections 15 and 16 come into operation on 1 January 2024.')
        b=self.statement('Section 16 in relation to section 82B has effect for the year of assessment 2025 and subsequent years of assessment.')
        self.assertEqual(bind_section([a,b],16)['status'],'direct_label_with_qualified_overlap')
        self.assertIsNone(bind_section([a,b],16)['label'])
    def test_default_partition(self):
        a=self.statement('Except for sections 4 and 22, the provisions of this Chapter shall have effect for the year of assessment 1984 and subsequent years of assessment.')
        b=self.statement('Sections 4 and 2 shall be deemed to have come into force on 21 October 1983.')
        self.assertEqual(partition_check([a,b])['uncovered'],['22'])
        self.assertEqual(partition_check([a,b])['unexpected'],['2'])
        self.assertEqual(bind_section([a,b],5)['label']['start'],1984)
    def test_unknown_territory(self):
        a=self.statement('This Chapter comes into operation in the Federal Territories on 1 January 2024.')
        self.assertNotEqual(a['status'],'candidate')
        self.assertFalse(bind_section([a],4)['legal_replay_eligible'])
    def test_compare_axes(self):
        a=label('calendar','2005-01-01',None,'date_from')
        b=label('assessment_year',2005,None,'assessment_year_interval')
        self.assertEqual(start_relation(a,b),'incomparable_temporal_axes')
        self.assertEqual(start_relation(b,b),'same_start_label')
        self.assertEqual(start_relation(b,b,same_instrument=False),'scope_unaligned')
        self.assertEqual(start_relation(None,b),'unresolved_label')
    def test_distinct_labels(self):
        a=self.statement('Section 2 comes into operation on 1 January 2024.')
        b=self.statement('Section 2 comes into operation on 1 January 2025.')
        self.assertEqual(bind_section([a,b],2)['status'],'multiple_direct_labels')
    def test_finite_relation_oracle(self):
        values=[None,label('act_commencement',None,None,'relative_act_event')]
        for axis,starts in [('assessment_year',[2004,2005,2006]),('calendar',['2004-01-01','2005-01-01','2006-01-01']),('financial_year_start',['2004-01-01','2005-01-01','2006-01-01'])]:
            values.extend(label(axis,x,None,'test') for x in starts)
        for a,b,aligned in itertools.product(values,values,[False,True]):
            r=start_relation(a,b,same_instrument=aligned)
            if not aligned:expected='scope_unaligned'
            elif a is None or b is None:expected='unresolved_label'
            elif a['axis']!=b['axis']:expected='incomparable_temporal_axes'
            elif a['start'] is None or b['start'] is None:expected='relative_event_unresolved'
            else:expected={-1:'earlier_start_label',0:'same_start_label',1:'later_start_label'}[(a['start']>b['start'])-(a['start']<b['start'])]
            self.assertEqual(r,expected)
    def test_no_reprint_default(self):
        self.assertEqual(bind_section([],4)['status'],'no_direct_label')
        self.assertFalse(bind_section([],4)['legal_replay_eligible'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path)
    p.add_argument('--context',type=Path);p.add_argument('--replay',type=Path)
    p.add_argument('--output',type=Path);p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:unittest.main(argv=['commencement_v32.py'],verbosity=2)
    elif not a.corpus or not a.context or not a.replay or not a.output:p.error('supply corpus, --context, --replay, --output or --self-test')
    else:run(a.corpus,a.context,a.replay,a.output)
