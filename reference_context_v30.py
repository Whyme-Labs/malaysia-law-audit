#!/usr/bin/env python3
"""Evidence-bound reference-context triage and literal amendment operation graph.

No inferred legal validity, commencement ordering, automatic IR promotion, or
redistribution of source provision text. All automatic results require review.
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from amendment_audit import parse_file
from corpus_scan import read_record
from reference_spans import ROOT, PIN, BASE_TREE, canonical, git, git_blob, require, sha256

ROMANS = ('II','III','IV','V','VI','VII','VIII','IX','X','XI','XII','XIII','XIV','XV','XVI','XVII','XVIII','XIX','XX')
ID = r'\d+[a-z]*'
TOC = re.compile(r'^\|\s*\[((?:s|sec)-\d+\.md)\]\(\1\)\s*\|\s*Section\s+(\d+)\.\s*(.*?)\s*\|\s*$', re.I)
START = re.compile(r'^Commencement of amendments? to the (.+)$', re.I)
TITLE = re.compile(r'^#\s+Finance(?:\s+\(No\.\s*\d+\))?(?:\s+Act)?\s+\d{4}\s+\[Act\s+\d+\]\s*$', re.I)
MAPPING = re.compile(r'^2\.\s+(.+?)\s+are amended in the manner specified in Chapters\s+(.+?)\s+respectively\.\s*$', re.I)
ACT = re.compile(r'(?:the\s+)?([^,\[\]]+?)\s+\[Act\s+(\d+)\]', re.I)
DECLARE = re.compile(r'\bwhich\s+(?:is referred to as|in this Chapter is referred to as)\s+(?:the\s+)?["“³]?(?:the\s+)?principal Act["”´]?\s*(?:in this Chapter)?\s*,\s*is amended\b', re.I)
NAMED = re.compile(r'\b(?:Act|Ordinance)\s+\d{4}\b|\[\s*Act\s+\d+\s*\]', re.I)
SIMPLE_HEADING = re.compile(r'^(?:Amendment of|Deletion of|Substitution of|New)\s+section\s+' + ID + r'$', re.I)

def norm(s):
    return ' '.join(s.split()).casefold()

def line_key(row, kind=None):
    return (kind or row['kind'], row['source'], row['line'], row['target'],
            row.get('source_sha256', row.get('baseline_source_sha256')))

def first_body(lines):
    return next(((i+1, s) for i,s in enumerate(lines[1:], 1) if s.strip()), (0,''))

class Sources:
    def __init__(self, corpus):
        self.root = corpus.resolve(strict=True)
        require(git(self.root,'rev-parse','HEAD') == PIN, 'Wrong corpus revision')
        require(not git(self.root,'status','--porcelain'), 'Dirty corpus')
        self.blobs = {}
        for item in subprocess.check_output(['git','-C',str(self.root),'ls-tree','-rz','HEAD']).split(b'\0'):
            if item:
                metadata, path = item.split(b'\t',1)
                _, typ, oid = metadata.split()
                if typ == b'blob':
                    self.blobs[path.decode('utf-8')] = oid.decode('ascii')
        self.cache = {}
    def get(self, path):
        if path not in self.blobs:
            return None
        if path not in self.cache:
            p = (self.root/path).resolve(strict=True)
            require(self.root in p.parents and p.is_file(), 'Invalid source path')
            raw = p.read_bytes()
            require(git_blob(raw) == self.blobs[path], 'Source blob drift: '+path)
            self.cache[path] = (raw.decode('utf-8-sig').splitlines(), self.blobs[path], sha256(raw))
        return self.cache[path]
    def evidence(self, path, line=None):
        x = self.get(path)
        require(x is not None, 'Missing pinned evidence: '+path)
        out = {'path':path,'blob':x[1]}
        if line is not None:
            out['line'] = line
        return out

def arrangement(lines):
    entries = []
    for n,line in enumerate(lines,1):
        m = TOC.fullmatch(line)
        if not m:
            continue
        file, section, heading = m.groups()
        if int(section) != int(re.search(r'\d+',file).group()):
            return None
        entries.append({'file':file,'section':int(section),'heading':heading,'toc_line':n})
    if not entries or len({x['file'] for x in entries}) != len(entries):
        return None
    if [x['section'] for x in entries] != list(range(1,len(entries)+1)):
        return None
    return entries

def mapping(line):
    m = MAPPING.fullmatch(line)
    if not m:
        return None
    left, right = m.groups()
    acts = []
    pos = 0
    item = re.compile(r'(?:the\s+)?([^,\[\]]+?)\s+\[Act\s+(\d+)\]',re.I)
    separator = re.compile(r'\s*(?:,\s*(?:and\s+)?|and\s+)',re.I)
    while pos < len(left):
        if acts:
            sep = separator.match(left,pos)
            if not sep:
                return None
            pos = sep.end()
        a = item.match(left,pos)
        if not a:
            return None
        title = a[1].strip()
        if not title or re.match(r'^(?:and|the)\b',title,re.I):
            return None
        acts.append({'title':title,'act':a[2]})
        pos = a.end()
    if not acts or len(acts)>len(ROMANS):
        return None
    if len({x['act'] for x in acts}) != len(acts):
        return None
    roman = re.findall(r'\b[IVXLCDM]+\b',right)
    if tuple(roman) != ROMANS[:len(acts)]:
        return None
    if re.sub(r'\b[IVXLCDM]+\b|,|\band\b|\s','',right):
        return None
    return acts

def correct_heading(entry, lines):
    return bool(lines) and norm(lines[0]) == norm(f"# Section {entry['section']}. {entry['heading']}")

def finance_chapters(entries, acts, declarations):
    """Require independently concordant section-2 mapping, chapter headings and declaration.
    A chapter with no declaration is deferred, but its boundary is retained."""
    starts = [(i, START.fullmatch(e['heading'])) for i,e in enumerate(entries)]
    starts = [(i,m[1]) for i,m in starts if m]
    if not acts or len(starts) != len(acts):
        return None
    chapters = []
    for k, ((i, title), act) in enumerate(zip(starts,acts)):
        title = norm(title)
        matches = [a for a in acts if norm(a['title']) == title or
                   (len(title)>=12 and norm(a['title']).startswith(title+' '))]
        if len(matches)!=1 or matches[0] != act or i+1>=len(entries):
            return None
        decl_entry = entries[i+1]
        decl = declarations.get(decl_entry['file'])
        if decl:
            line_no, first = first_body(decl)
            md = DECLARE.search(first)
            if not (correct_heading(decl_entry,decl) and md and 'in this chapter' in norm(md[0])
                    and norm(first[:md.start()]).endswith(norm(act['title'])+',')
                    and re.match(r'^'+str(decl_entry['section'])+r'\.\s+',first)):
                decl = None
        end = entries[starts[k+1][0]]['section']-1 if k+1<len(starts) else entries[-1]['section']
        chapters.append({**act,'start':entries[i]['section'],'end':end,
                         'declaration_file':decl_entry['file'] if decl else None,
                         'declaration_line':line_no if decl else None,
                         'commencement_file':entries[i]['file']})
    return chapters

def context_index(sources, instrument):
    readme = sources.get(instrument+'/README.md')
    if not readme:
        return {'entries':[], 'chapters':[], 'reason':'no_arrangement'}
    entries = arrangement(readme[0])
    if not entries:
        return {'entries':[], 'chapters':[], 'reason':'unsupported_arrangement'}
    out = {'entries':entries,'chapters':[],'reason':'not_supported_finance_mapping'}
    if not readme[0] or not TITLE.fullmatch(readme[0][0]):
        return out
    map_file = sources.get(instrument+'/'+entries[1]['file']) if len(entries)>1 else None
    if not map_file or not correct_heading(entries[1],map_file[0]):
        return out
    map_line, line = first_body(map_file[0])
    acts = mapping(line)
    if not acts:
        return out
    declarations = {}
    for i,e in enumerate(entries[:-1]):
        if START.fullmatch(e['heading']):
            f = entries[i+1]['file']
            got = sources.get(instrument+'/'+f)
            if got:
                declarations[f] = got[0]
    chapters = finance_chapters(entries,acts,declarations)
    if chapters is None:
        return out
    out.update({'chapters':chapters,'reason':'mapped_chapters','mapping':sources.evidence(instrument+'/'+entries[1]['file'],map_line),
                'arrangement':sources.evidence(instrument+'/README.md')})
    return out

def find_entry(idx, file):
    return next((e for e in idx['entries'] if e['file']==file),None)

def find_chapter(idx, section):
    return next((c for c in idx['chapters'] if c['start']<section<=c['end'] and c['declaration_file']),None)

def heading_artifact(lines, row, next_entry, next_lines):
    if not (next_entry and next_lines and correct_heading(next_entry,next_lines) and
            SIMPLE_HEADING.fullmatch(next_entry['heading'])):
        return False
    n = row['line']
    if n != max((i for i,s in enumerate(lines,1) if s.strip()),default=0):
        return False
    current = lines[n-1].rstrip()
    h = next_entry['heading']
    a = len(current)-len(h)
    if a<0 or norm(current[a:])!=norm(h) or row['token_span_codepoints'][0]<a:
        return False
    prefix = current[:a]
    return not prefix.strip() or bool(re.search(r'[.!?]["”´’\']*[.!?]?\s+$',prefix))

def amendment_instruction(first, section, chapter, filename):
    if not re.match(r'^'+str(section)+r'\.\s+',first):
        return False
    if not re.search(r'\bis amended\b',first,re.I):
        return False
    if re.search(r'\bprincipal Act\b',first,re.I):
        if filename == chapter['declaration_file']:
            return bool(DECLARE.search(first))
        return not NAMED.search(first)
    return False

def direct_role(line,row,chapter,is_declaration):
    a,b = row['reference_span_codepoints']
    prefix, suffix = line[:a],line[b:]
    if NAMED.search(line) and not is_declaration:
        return None
    if re.search(r'\binserting after\s*$',prefix,re.I):
        return 'insertion_anchor'
    if re.search(r'\bdeleting\s*$',prefix,re.I):
        return 'deletion_target'
    if re.search(r'\bsubstituting for\s*$',prefix,re.I):
        return 'replacement_target'
    if re.search(r'\bis amended in\s*$',prefix,re.I) or re.match(r'^\s+of the principal Act\s+is amended\b',suffix,re.I):
        return 'amendment_target'
    return None

def prior_review_index(spans):
    # Earlier independently replayed review reports. The v0.29 exact spans are
    # assigned only when the original line-level key is unique in the baseline.
    by_key = defaultdict(list)
    for r in spans:
        by_key[line_key(r)].append(r)
    out = {}
    def bind(row,kind,version,status,blob):
        matches = by_key[line_key(row,kind)]
        require(len(matches)==1,'Prior review cannot be uniquely bound')
        r=matches[0]
        require(r['source_blob']==blob,'Prior review blob drift')
        require(r['occurrence_id'] not in out,'Prior review double count')
        out[r['occurrence_id']]={'version':version,'status':status}
    def load(name, expected):
        raw=(ROOT/'formal'/name).read_bytes()
        require(git_blob(raw)==expected,'Frozen review drift: '+name)
        return json.loads(raw)
    s=load('schedule-reference-report.json','c8769af95a840f0018ae3e129c462f5b077138f0')
    for r in s['results']:
        bind(r,'missing_from_snapshot','v0.26',r['status'],r['source_blob'])
    f=load('finance-reference-report.json','95e626bc93013bfa9cfd5ee20a709618991e8fe8')
    for x in f['results']:
        r=x['result']; a=x['anchor']
        bind(a,'missing_from_snapshot','v0.27',r['status'],a['source_blob'])
    h=load('finance-683-review.json','0785dfc46ac6f10a2c6265c2a3eb624abdf61917')
    for r in h['cases']:
        bind(r,'missing_from_snapshot','v0.28',r['role'],r['source_blob'])
    i=load('inactive-target-review.json','433be1f2608f8ce24358bdad3dfa2209de0fa294')
    for r in i['cases']:
        bind(r,'inactive_or_empty_target','v0.25',r['bucket'],r['source_blob'])
    require(Counter(x['version'] for x in out.values()) ==
            {'v0.25':19,'v0.26':43,'v0.27':48,'v0.28':22},'Prior review counts drift')
    return out,h,f

def target_index(sources):
    acts=defaultdict(lambda:defaultdict(list))
    folders=defaultdict(set)
    for p in sources.blobs:
        bits=p.split('/')
        if len(bits)!=4 or bits[0]!='acts':
            continue
        m=re.match(r'^(\d+)-',bits[2])
        if not m:
            continue
        act=m[1]
        folder='/'.join(bits[:3])
        folders[act].add(folder)
        if bits[3].startswith(('s-','sec-')):
            sid=parse_file(bits[3])
            if sid:
                acts[act][sid].append(p)
    return acts,folders

def target_state(sources,idx,act,target):
    acts,folders=idx
    if not folders.get(act):
        return {'status':'instrument_not_indexed','files':[]}
    if len(folders[act])!=1:
        return {'status':'instrument_ambiguous','files':[]}
    paths=acts.get(act,{}).get(target,[])
    records=[]
    for p in sorted(paths):
        lines,blob,_=sources.get(p)
        r=read_record(sources.root/p,sources.root)
        records.append({'path':p,'blob':blob,'state':r['status']})
    return {'status':'target_not_indexed' if not paths else 'target_ambiguous' if len(paths)!=1 else records[0]['state'],'files':records}

def classify(sources,idx,targets,row):
    path=row['source']
    lines,blob,digest=sources.get(path)
    require(blob==row['source_blob'] and digest==row['source_sha256'],'Span source drift')
    line=lines[row['line']-1]
    a,b=row['token_span_codepoints']
    require(line[a:b].upper()==row['target'],'Span target drift')
    file=path.rsplit('/',1)[1]; inst=row['instrument']
    e=find_entry(idx,file)
    defer=lambda reason:{'status':'deferred','reason':reason}
    if not e or not correct_heading(e,lines):
        return defer('arrangement_or_source_heading_unconfirmed')
    next_e=next((x for x in idx['entries'] if x['section']==e['section']+1),None)
    nxt=sources.get(inst+'/'+next_e['file']) if next_e else None
    if nxt and heading_artifact(lines,row,next_e,nxt[0]):
        return {'status':'next_heading_artifact_candidate','evidence':{
            'next_heading':sources.evidence(inst+'/'+next_e['file'],1),
            'arrangement':sources.evidence(inst+'/README.md',next_e['toc_line'])}}
    chapter=find_chapter(idx,e['section'])
    if not chapter:
        return defer('principal_chapter_unconfirmed')
    first_n,first=first_body(lines)
    principal={'act':chapter['act'],'title':chapter['title'],'mapping':idx['mapping'],
               'declaration':sources.evidence(inst+'/'+chapter['declaration_file'],chapter['declaration_line']),
               'chapter_start':chapter['start'],'chapter_end':chapter['end']}
    if not amendment_instruction(first,e['section'],chapter,file):
        # Historical-transition candidate only with explicit prior-version wording
        # and a verified principal designation within this exact chapter.
        if re.search(r'\bprincipal Act\s*,?\s*prior to the amendment\b',line,re.I):
            return {'status':'prior_version_reference_candidate','principal':principal}
        return defer('amendment_instruction_unconfirmed')
    if row['line']==first_n:
        role=direct_role(line,row,chapter,file==chapter['declaration_file'])
        if not role:
            return defer('direct_anchor_role_unconfirmed')
        return {'status':role+'_candidate','principal':principal,
                'snapshot_target':target_state(sources,targets,chapter['act'],row['target']),
                'evidence':{'instruction':sources.evidence(path,first_n)}}
    if NAMED.search(line):
        return defer('competing_named_instrument_on_reference_line')
    # This is a scope hypothesis only, not an asserted binding to the principal Act.
    return {'status':'embedded_amendment_context_candidate','possible_principal':principal,
            'evidence':{'instruction':sources.evidence(path,first_n)}}

def whole_operation(heading, first, lines):
    """Return only whole-section operations concordant in heading, body instruction and inserted/replaced label."""
    m=re.fullmatch(r'(New|Deletion of|Substitution of|Amendment of)\s+section\s+('+ID+r')',heading,re.I)
    if not m:
        return None
    mode,target=m[1].casefold(),m[2].upper()
    label=re.compile(r'^\s*["“‘\']?\s*'+re.escape(target)+r'\.\s',re.I)
    has_label=any(label.match(line) for line in lines)
    if mode=='new':
        anchor=re.search(r'\bby inserting after section\s+('+ID+r')\s+the following section\s*:\s*$',first,re.I)
        if anchor and has_label:
            return {'operation':'insert','target':target,'after':anchor[1].upper()}
    elif mode=='deletion of':
        if re.search(r'\bby deleting section\s+'+re.escape(target)+r'\s*\.\s*$',first,re.I):
            return {'operation':'delete','target':target}
    elif mode in {'substitution of','amendment of'}:
        if has_label and re.search(r'\bby substituting for section\s+'+re.escape(target)+r'\s+the following section\s*:\s*$',first,re.I):
            return {'operation':'replace','target':target}
    return None

def operations(sources,indexes):
    out=[]
    for inst,idx in sorted(indexes.items()):
        for e in idx['entries']:
            c=find_chapter(idx,e['section'])
            if not c:
                continue
            if not re.match(r'^(?:New|Deletion of|Substitution of|Amendment of)\s+section\b',e['heading'],re.I):
                continue
            path=inst+'/'+e['file']; record=sources.get(path)
            if not record or not correct_heading(e,record[0]):
                continue
            first_n,first=first_body(record[0])
            if not amendment_instruction(first,e['section'],c,e['file']):
                continue
            op=whole_operation(e['heading'],first,record[0][first_n:])
            if not op:
                continue
            out.append({**op,'amending_instrument':inst,'amending_section':e['section'],'principal_act':c['act'],
                        'source':sources.evidence(path,first_n),
                        'declaration':sources.evidence(inst+'/'+c['declaration_file'],c['declaration_line']),
                        'operation_id':sha256(canonical([PIN,path,record[1],op])),
                        'commencement':'unverified','review_required':True,'ir_eligible':False})
    require(len(out)==len({o['operation_id'] for o in out}),'Operation identity collision')
    return out

def literal_edges(ops):
    out=[]
    groups=defaultdict(list)
    for o in ops:
        groups[(o['amending_instrument'],o['principal_act'])].append(o)
    for group in groups.values():
        for ins in group:
            if ins['operation']!='insert':
                continue
            for other in group:
                if ins['operation_id']==other['operation_id'] or other['target']!=ins['after']:
                    continue
                if other['operation'] not in {'delete','insert'}:
                    continue
                out.append({'anchor_operation_id':other['operation_id'],'insertion_operation_id':ins['operation_id'],
                            'anchor':ins['after'],'relation':'deleted_positional_anchor' if other['operation']=='delete' else 'inserted_positional_anchor',
                            'anchor_document_section':other['amending_section'],'insertion_document_section':ins['amending_section'],
                            'effective_order':'unknown','review_required':True,'ir_eligible':False})
    return sorted(out,key=lambda x:(x['anchor_operation_id'],x['insertion_operation_id']))

def run(corpus, span_path, output):
    sources=Sources(corpus)
    output=output.resolve()
    require(not output.exists() and sources.root not in output.parents,'Invalid output location')
    spans=json.loads(span_path.read_bytes())
    require(spans['corpus_revision']==PIN and spans['frozen_baseline_tree']==BASE_TREE,'Span report provenance mismatch')
    require(spans['research_revision']==git(ROOT,'rev-parse','HEAD'),'Span report not generated at this revision')
    rows=spans['occurrences']
    require(len(rows)==len({r['occurrence_id'] for r in rows})==459,'Span inventory mismatch')
    require(Counter(r['kind'] for r in rows)=={'missing_from_snapshot':440,'inactive_or_empty_target':19},'Candidate counts drift')
    for r in rows:
        a,b=r['token_span_codepoints']
        require(r['occurrence_id']==sha256(canonical([PIN,r['source'],r['source_blob'],r['line'],a,b])),'Invalid span identity')
    prior,hist,finance=prior_review_index(rows)
    indexes={i:context_index(sources,i) for i in sorted({r['instrument'] for r in rows})}
    targets=target_index(sources)
    results=[]
    for r in rows:
        previous=prior.get(r['occurrence_id'])
        auto=classify(sources,indexes[r['instrument']],targets,r)
        results.append({'occurrence_id':r['occurrence_id'],'source':r['source'],'line':r['line'],'target':r['target'],
                        'source_blob':r['source_blob'],'token_span_codepoints':r['token_span_codepoints'],
                        'kind':r['kind'],'prior_review':previous,'automatic':auto,
                        'queue':'prior_review_preserved' if previous else 'deferred' if auto['status']=='deferred' else 'new_context_candidate',
                        'legal_status':'independent_review_pending','ir_eligible':False})
    require(len(results)==459,'Result conservation failed')
    pending=[r for r in results if not r['prior_review']]
    require(len(pending)==327 and all(r['kind']=='missing_from_snapshot' for r in pending),'Outstanding ledger mismatch')
    auto_count=Counter(r['automatic']['status'] for r in pending)
    deferred=Counter(r['automatic']['reason'] for r in pending if r['automatic']['status']=='deferred')
    known683={(r['source'],r['line'],r['target']):r for r in hist['cases']}
    comparison=[]
    for r in results:
        k=(r['source'],r['line'],r['target'])
        if k not in known683:
            continue
        h=known683[k]; a=r['automatic']
        role=a['status'].removesuffix('_candidate')
        if role=='embedded_amendment_context':
            role='embedded_reference'
        principal=a.get('principal',a.get('possible_principal',{})).get('act')
        comparison.append({'occurrence_id':r['occurrence_id'],'expected_role':h['role'],'observed_role':role,
                           'expected_act':h['principal_act'],'observed_act':principal,
                           'matches':role==h['role'] and principal==h['principal_act']})
    require(len(comparison)==22,'Development comparison incomplete')
    expected_headings={(x['anchor']['source'],x['anchor']['line'],x['anchor']['target'])
                       for x in finance['results'] if x['result']['status']=='next_heading_artifact'}
    observed_headings={(r['source'],r['line'],r['target']) for r in results if r['automatic']['status']=='next_heading_artifact_candidate'}
    ops=operations(sources,indexes); edges=literal_edges(ops)
    by_id={o['operation_id']:o for o in ops}
    act683=[e for e in edges if by_id[e['anchor_operation_id']]['amending_instrument']=='acts/2007/683-finance' and
            e['anchor']=='110A' and e['relation']=='deleted_positional_anchor' and e['anchor_document_section']==24 and e['insertion_document_section']==25]
    require(len(act683)==1,'Known Act 683 positional dependency not recovered')
    counts={'all_candidate_occurrences':459,'prior_review_preserved':len(prior),'outstanding_missing':len(pending),
            'new_context_candidates':sum(r['queue']=='new_context_candidate' for r in pending),
            'deferred':sum(r['queue']=='deferred' for r in pending),'new_confirmed_legal_defects':0,
            'finance_instruments_with_mapping':sum(bool(i['chapters']) for i in indexes.values()),
            'confirmed_declaration_chapters':sum(bool(c['declaration_file']) for i in indexes.values() for c in i['chapters']),
            'whole_section_operation_candidates':len(ops),'literal_dependency_edges':len(edges),
            'act683_development_agreements':sum(x['matches'] for x in comparison),
            'act683_development_total':len(comparison),
            'previous_heading_candidates_recovered':len(expected_headings & observed_headings),'previous_heading_total':len(expected_headings)}
    require(counts['new_context_candidates']+counts['deferred']==327,'Queue conservation failed')
    report={'version':'v0.30','corpus_revision':PIN,'research_revision':git(ROOT,'rev-parse','HEAD'),
            'span_report_sha256':sha256(span_path.read_bytes()),'scope':'Automatic review triage and literal relationships; no current-law or legal-effect determination',
            'counts':counts,'new_candidate_roles':dict(sorted(auto_count.items())),'deferral_reasons':dict(sorted(deferred.items())),
            'development_comparison':comparison,'operation_candidates':ops,'literal_dependency_edges':edges,'results':results}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as f:
        f.write(json.dumps(report,indent=2,ensure_ascii=False).encode()+b'\n')
    print(json.dumps({'counts':counts,'new_candidate_roles':report['new_candidate_roles'],
                      'deferral_reasons':report['deferral_reasons'],'report_sha256':sha256(output.read_bytes())},indent=2))

class Tests(unittest.TestCase):
    def test_mapping(self):
        x=mapping('2. The Income Tax Act 1967 [Act 53], the Stamp Act 1949 [Act 378] and the Labuan Business Activity Tax Act 1990 [Act 445] are amended in the manner specified in Chapters II, III and IV respectively.')
        self.assertEqual([a['act'] for a in x],['53','378','445'])
        self.assertEqual(x[-1]['title'],'Labuan Business Activity Tax Act 1990')
    def test_two_act_mapping(self):
        x=mapping('2. The A Act 2000 [Act 1] and the B Act 2001 [Act 2] are amended in the manner specified in Chapters II and III respectively.')
        self.assertEqual(x,[{'title':'A Act 2000','act':'1'},{'title':'B Act 2001','act':'2'}])
    def test_oxford_comma_mapping(self):
        x=mapping('2. The A Act 2000 [Act 1], the B Act 2001 [Act 2], and the C Act 2002 [Act 3] are amended in the manner specified in Chapters II, III and IV respectively.')
        self.assertEqual([r['title'] for r in x],['A Act 2000','B Act 2001','C Act 2002'])
    def test_missing_separator(self):
        self.assertIsNone(mapping('2. The A Act 2000 [Act 1] the B Act 2001 [Act 2] are amended in the manner specified in Chapters II and III respectively.'))
    def test_mapping_drift(self):
        self.assertIsNone(mapping('2. The A Act 2000 [Act 1] and the B Act 2001 [Act 2] are amended in the manner specified in Chapters II and IV respectively.'))
    def test_mapping_duplicate(self):
        self.assertIsNone(mapping('2. The A Act 2000 [Act 1] and the B Act 2001 [Act 1] are amended in the manner specified in Chapters II and III respectively.'))
    def test_arrangement(self):
        self.assertEqual(arrangement(['| [s-001.md](s-001.md) | Section 1. Short title |'])[0]['section'],1)
        self.assertIsNone(arrangement(['| [s-002.md](s-002.md) | Section 2. Short title |']))
    def test_exact_heading(self):
        nxt={'section':2,'heading':'Amendment of section 20'}
        row={'line':3,'token_span_codepoints':[21,23]}
        self.assertTrue(heading_artifact(['# Section 1. Example','','Amendment of section 20'],row,nxt,['# Section 2. Amendment of section 20']))
        self.assertFalse(heading_artifact(['# Section 1. Example','','Amendment of section 20','More text'],row,nxt,['# Section 2. Amendment of section 20']))
        self.assertFalse(heading_artifact(['# Section 1. Example','','Amendment of section 20'],row,nxt,['# Section 2. Other heading']))
    def test_direct_role(self):
        line='5. The principal Act is amended by inserting after section 9 the following section:'
        a=line.index('section 9')
        self.assertEqual(direct_role(line,{'reference_span_codepoints':[a,a+9]}, {},False),'insertion_anchor')
        self.assertIsNone(direct_role(line+' Other Act 2000',{'reference_span_codepoints':[a,a+9]}, {},False))
    def test_instruction_scope(self):
        c={'declaration_file':'s-004.md'}
        self.assertTrue(amendment_instruction('5. The principal Act is amended by deleting section 9.',5,c,'s-005.md'))
        self.assertFalse(amendment_instruction('5. The Other Act 2000 is amended by deleting section 9.',5,c,'s-005.md'))
    def test_insert_evidence(self):
        x=whole_operation('New section 10','5. The principal Act is amended by inserting after section 9 the following section:',['“10. New text.'])
        self.assertEqual(x,{'operation':'insert','target':'10','after':'9'})
        self.assertIsNone(whole_operation('New section 10','5. The principal Act is amended by inserting after section 9 the following section:',['11. Wrong label.']))
    def test_delete_and_replace(self):
        self.assertEqual(whole_operation('Deletion of section 9','4. The principal Act is amended by deleting section 9.',[])['target'],'9')
        self.assertEqual(whole_operation('Amendment of section 9','4. The principal Act is amended by substituting for section 9 the following section:',['9. Text.'])['operation'],'replace')
        self.assertIsNone(whole_operation('Deletion of section 9','4. The principal Act is amended by deleting section 8.',[]))
    def test_literal_edges_scoped(self):
        base={'amending_instrument':'A','principal_act':'1'}
        a={**base,'operation':'delete','target':'9','operation_id':'a','amending_section':4}
        b={**base,'operation':'insert','target':'10','after':'9','operation_id':'b','amending_section':5}
        c={**a,'principal_act':'2','operation_id':'c'}
        d={**a,'amending_instrument':'B','operation_id':'d'}
        result=literal_edges([a,b,c,d])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['effective_order'],'unknown')
        self.assertEqual(result[0]['relation'],'deleted_positional_anchor')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus',nargs='?',type=Path)
    p.add_argument('--spans',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--self-test',action='store_true')
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=['reference_context_v30.py'],verbosity=2)
    elif not a.corpus or not a.spans or not a.output:
        p.error('supply corpus, --spans and --output or --self-test')
    else:
        run(a.corpus,a.spans,a.output)
