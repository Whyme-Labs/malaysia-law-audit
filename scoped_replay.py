#!/usr/bin/env python3
"""Conservative scoped amendment replay for English legislative Markdown.
No fuzzy repair. Unsupported language, grammar or scope blocks automatic replay.
The live pilot uses pinned Git blobs from Act 709 and Act A1727.
"""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, unicodedata, urllib.request, unittest
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q = r'“([^”]+)”'
WORD = r'words?'
LABEL = r'\(([a-zA-Z0-9]+)\)'

@dataclass(frozen=True)
class Operation:
    kind: str
    scope: tuple = ()  # e.g. ('subsection:2', 'paragraph:a')
    old: str = ''
    new: str = ''
    marker: str = ''
    language: str = 'any'
    at_paragraph_end: bool = False

class Blocked(ValueError): pass

def norm(s):
    return ' '.join(unicodedata.normalize('NFC', s).split())

def comparison(s):
    # Normalize formatting only; statutory numbered labels use small capitals.
    s=re.sub(r'(?m)^(\d+)([a-z])\.',lambda m:m[1]+m[2].upper()+'.',s)
    s=re.sub(r'\((\d+)([a-z])\)',lambda m:'('+m[1]+m[2].upper()+')',s)
    return norm(s)

def editorial_comparison(s):
    return re.sub(r'(\(Deleted by Act [A-Z0-9]+\))[.;]', r'\1.', comparison(s))

def section_body(s): return s.split('\n',1)[1].strip() if s.startswith('#') else s.strip()

def general_rename(s,section):
    # A1727 s2 excludes all of s9 and the definition of register in s4.
    if str(section)=='9': return s
    pattern=re.compile(r'\bdata users?\b',re.I)
    def replace(m):
        old=m[0]; replacement='data controllers' if old.lower().endswith('users') else 'data controller'
        if old.isupper(): return replacement.upper()
        if old.istitle(): return replacement.title()
        if old[0].isupper(): return replacement.capitalize()
        return replacement
    if str(section)=='4':
        return '\n'.join(line if line.startswith('"register"') else pattern.sub(replace,line) for line in s.split('\n'))
    return pattern.sub(replace,s)

def extract(amendment):
    """Parse a restricted set of Malaysian amendment instructions.
    The source uses paragraphs with hierarchical enumerators. Every directive must
    match a supported grammar, or the entire amendment unit is blocked.
    Returns principal section ID, operations, and unparsed directives.
    """
    body=section_body(amendment)
    chunks=re.split(r'\n\s*\n',body)
    target=None; inherited=(); contexts={}; operations=[]; rejected=[]; pending=None
    for i,part in enumerate(chunks):
        part=norm(part)
        if not part: continue
        if pending is not None:
            m=re.fullmatch(r'“(.+?)”[.;]?(?:\s+and)?[.;]?',part)
            if not m:
                rejected.append('missing quoted numbered payload'); pending=None
            else:
                payload=m[1]; marker=re.match(LABEL,payload)
                if not marker: rejected.append('payload lacks numbered label')
                else: operations.append(Operation('insert_unit',pending[0],new=payload,marker=marker[1].upper(),language=pending[1]))
                pending=None; continue
        if i==0:
            part=re.sub(r'^\d+[a-z]*\.\s*','',part,flags=re.I)
            direct=re.match(r'Paragraph (\d+[a-z]*)'+LABEL+r' of the principal Act is deleted\.$',part,re.I)
            if direct:
                return direct[1].upper(),[Operation('delete_unit',('paragraph:'+direct[2].lower(),))],[]
            intro=re.search(r'\b(?:Section|Subsection)\s+(\d+[a-z]*)(?:\(([a-z0-9]+)\))?\s+of the principal Act is amended(?:\s*[-—–]|\s+)',part,re.I)
            if not intro:
                return None,[],['unsupported section introduction']
            target=intro[1].upper(); inherited=('subsection:'+intro[2].upper(),) if intro[2] else ()
            part=part[intro.end():].strip()
            if not part: continue
            level=0
        else:
            marker=re.match(r'^\(([a-zA-Z]+)\)\s*',part)
            if not marker:
                rejected.append('unrecognized enumerated directive: '+part[:110]); continue
            tag=marker[1]; part=part[marker.end():]
            if tag.isupper():level=3
            elif tag in ('i','ii','iii','iv','v','vi','vii','viii','ix','x') and 1 in contexts:level=2
            else:level=1
            for k in list(contexts):
                if k>=level: del contexts[k]
        scope, language = contexts[max(contexts)] if contexts else (inherited,'any')
        # Parse explicit scope prefixes, including nesting and language restrictions.
        while True:
            m=re.match(r'^in (subsection|paragraph) '+LABEL+r'\s*[,—–-]?\s*',part,re.I)
            if m:
                kind=m[1].lower(); label=m[2].upper() if kind=='subsection' else m[2].lower()
                scope=tuple(x for x in scope if not x.startswith(kind+':') and not (kind=='subsection' and x.startswith('paragraph:')))+(kind+':'+label,)
                part=part[m.end():]; continue
            m=re.match(r'^in the (English|national) language text\s*[,—–-]?\s*',part,re.I)
            if m:language='en' if m[1].lower()=='english' else 'ms';part=part[m.end():];continue
            break
        contexts[level]=(scope,language)
        if not part: continue
        # The exact instruction must be completely consumed, except list punctuation.
        part=re.sub(r'[.;]\s*(?:and)?\s*$','',part).strip()
        patterns=[('replace',rf'by substituting for the {WORD} {Q} the {WORD} {Q}'),('delete',rf'by deleting the {WORD} {Q}'),('insert_after',rf'by inserting after the {WORD} {Q} the {WORD} {Q}'),('append',rf'by inserting the {WORD} {Q} at the end of the paragraph'),('replace_at_paragraph_end',rf'by substituting for the {WORD} {Q} at the end of the paragraph a full stop')]
        matched=False
        for kind,pat in patterns:
            m=re.fullmatch(pat,part,re.I)
            if not m:continue
            g=m.groups(); matched=True
            if kind in {'append','replace_at_paragraph_end'}:
                if not scope or not scope[-1].startswith('paragraph:'):
                    rejected.append('end-of-paragraph directive lacks explicit paragraph scope')
                elif kind=='append':
                    operations.append(Operation(kind,scope,new=g[0],language=language))
                else:
                    operations.append(Operation('replace',scope,old=g[0],new='.',language=language,at_paragraph_end=True))
            else:operations.append(Operation(kind,scope,old=g[0],new=g[1] if len(g)==2 else '.' if kind=='replace' else '',language=language))
            break
        if matched:continue
        m=re.fullmatch(r'by deleting (subsection|paragraph) '+LABEL,part,re.I)
        if m:
            kind=m[1].lower(); operations.append(Operation('delete_unit',scope+(kind+':'+(m[2].upper() if kind=='subsection' else m[2].lower()),),language=language));continue
        m=re.fullmatch(r'by inserting after (subsection|paragraph) '+LABEL+r' the following (subsection|paragraph):',part,re.I)
        if m and m[1].lower()==m[3].lower():
            kind=m[1].lower();pending=(scope+(kind+':'+(m[2].upper() if kind=='subsection' else m[2].lower()),),language);continue
        rejected.append(part[:180])
    if pending:rejected.append('missing insertion payload')
    return target,operations,rejected

ROMAN_PARAGRAPH_LABELS = {'i','ii','iii','iv','v','vi','vii','viii','ix','x'}

def paragraph_successor(label):
    return chr(ord(label)+1) if len(label)==1 and label!='z' else None

def guard_paragraph_role(matches, idx, descriptor):
    # Reuse the existing paragraph-end distinction; do not change any slice
    # boundaries or infer a new nesting tree. A raw Roman hit already skipped
    # by that distinction cannot also be a typed paragraph target.
    parent=None; nested=set(); uncertain=set()
    for i,match in enumerate(matches):
        tag=match[1].lower()
        if tag in ROMAN_PARAGRAPH_LABELS:
            if parent is None:
                uncertain.add(i); continue
            predecessor=matches[parent][1].lower()
            if tag!=paragraph_successor(predecessor):
                nested.add(i); continue
            # A Roman label that also looks like the alphabetic successor is
            # only accepted in a contiguous predecessor/label/successor run.
            # Without both neighbors, or with intervening Roman marks, hold
            # both sides of the uncertain boundary rather than guessing.
            following=matches[i+1][1].lower() if i+1<len(matches) else None
            if i!=parent+1 or following!=paragraph_successor(tag):
                uncertain.update((parent,i))
        parent=i
    if idx in nested:raise Blocked('nested_roman_paragraph_label:'+descriptor)
    if idx in uncertain:raise Blocked('ambiguous_roman_paragraph_boundary:'+descriptor)

def scope_bounds(text, scope):
    lo,hi=0,len(text)
    for level,descriptor in enumerate(scope):
        kind,label=descriptor.split(':',1); segment=text[lo:hi]
        if kind=='subsection': pattern=r'(?m)^(?:\d+[a-z]*\.\s*)?\((\d+[a-z]*)\)\s*'
        elif kind=='paragraph': pattern=r'(?m)^\(([a-z]+)\)\s*'
        else:raise Blocked('unsupported_scope:'+kind)
        matches=list(re.finditer(pattern,segment,re.I)); hits=[(i,m) for i,m in enumerate(matches) if m[1].lower()==label.lower()]
        if len(hits)!=1:raise Blocked('nonunique_scope:'+descriptor+':'+str(len(hits)))
        idx,m=hits[0]; start=lo+m.start(); end=lo+(matches[idx+1].start() if idx+1<len(matches) else len(segment))
        # Roman-numbered subparagraphs are part of their alphabetic parent. Skip
        # subsequent roman labels when resolving a paragraph, unless this is an
        # actual alphabetic successor (e.g. h -> i).
        if kind=='paragraph':
            guard_paragraph_role(matches,idx,descriptor)
            successor=paragraph_successor(label)
            for nxt in matches[idx+1:]:
                tag=nxt[1].lower()
                if tag in ROMAN_PARAGRAPH_LABELS and tag!=successor:continue
                end=lo+nxt.start();break
            else:end=hi
        lo,hi=start,end
    return lo,hi

def apply_operation(text,op,act='A1727'):
    if op.language not in ('en','any'):return text,'skipped_other_language'
    if (op.kind=='append' or op.at_paragraph_end) and (not op.scope or not op.scope[-1].startswith('paragraph:')):
        raise Blocked('missing_paragraph_scope')
    lo,hi=scope_bounds(text,op.scope); scoped=text[lo:hi]
    if op.kind=='insert_unit':
        kind=op.scope[-1].split(':')[0]; parent=op.scope[:-1]; marker=op.marker.lower() if kind=='paragraph' else op.marker.upper()
        # Confirm absent in the same parent before inserting.
        plo,phi=scope_bounds(text,parent); parent_text=text[plo:phi]
        if re.search(r'(?mi)^(?:\d+[a-z]*\.\s*)?\('+re.escape(marker)+r'\)\s',parent_text):raise Blocked('insert_target_exists')
        payload=re.sub(r'^\([a-zA-Z0-9]+\)',f'({marker})',op.new)
        new=scoped.rstrip()+'\n'+payload+ ('\n' if hi<len(text) else '')
    elif op.kind=='delete_unit':
        if re.search(r'\(Deleted by Act ',scoped):raise Blocked('already_deleted')
        prefix=re.match(r'^(?:\d+[a-z]*\.\s*)?\([a-z0-9]+\)\s*',scoped,re.I)
        if not prefix:raise Blocked('missing_unit_prefix')
        new=prefix[0].rstrip()+f' (Deleted by Act {act}).'+ ('\n' if hi<len(text) else '')
    elif op.kind=='append':new=scoped.rstrip()+' '+op.new+ ('\n' if hi<len(text) else '')
    else:
        # Words must match exactly and cannot match inside another word.
        pat=(r'(?<!\w)' if op.old[0].isalnum() else '')+re.escape(op.old)+(r'(?!\w)' if op.old[-1].isalnum() else '')
        # A unique anchor means one *start position*, including overlapping
        # literal matches. finditer skips matches starting inside a prior hit.
        matcher=re.compile(pat)
        hits=[]; start=0
        while (match:=matcher.search(scoped,start)) is not None:
            hits.append(match); start=match.start()+1
        n=len(hits)
        if n!=1:raise Blocked(('missing_anchor' if n==0 else 'ambiguous_anchor')+':'+str(n))
        m=hits[0]
        # The accepted positional directive is narrower than an ordinary word
        # replacement. Preserve all original trailing whitespace and reject an
        # interior-only anchor, even if it is otherwise unique in this scope.
        if op.at_paragraph_end and m.end()!=len(scoped.rstrip()):
            raise Blocked('anchor_not_at_paragraph_end')
        replacement=op.new if op.kind=='replace' else '' if op.kind=='delete' else op.old+('' if op.new.startswith((',', '.', ';', ':')) else ' ')+op.new
        new=scoped[:m.start()]+replacement+scoped[m.end():]
    return text[:lo]+new+text[hi:],'applied'

def replay(original, operations, rejected=()):
    if rejected:return original,{'status':'unsupported','unparsed':list(rejected),'trace':[]}
    text=original;trace=[]
    for op in operations:
        try:text,status=apply_operation(text,op);trace.append({'kind':op.kind,'scope':list(op.scope),'status':status})
        except Blocked as e:
            trace.append({'kind':op.kind,'scope':list(op.scope),'status':str(e),'anchor_sha256':hashlib.sha256(op.old.encode()).hexdigest()});return original,{'status':'blocked','trace':trace}
    return text,{'status':'applied','trace':trace}

def classify(amendment):
    body=section_body(amendment)
    target,ops,rejected=extract(amendment)
    if target and not rejected:return 'scoped_replay'
    if 'wherever appearing' in body:return 'global_rename_with_exceptions'
    if 'following division' in body:return 'new_division'
    if 'following section:' in body:return 'new_section'
    if 'definition of' in body:return 'definition_patch_requires_parser'
    if 'national language text' in body:return 'other_language'
    if amendment.startswith('# Section 14. Saving'):return 'transitional_rule'
    return 'unsupported'

def blob_hash(text):
    b=text.encode('utf-8');return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()

def read_source(item,repo=None,cache=None):
    if cache: raw=(cache/item['name']).read_bytes()
    elif repo: raw=subprocess.check_output(['git','-C',str(repo),'show',item['ref']+':'+item['path']])
    else:
        url=f'https://raw.githubusercontent.com/lexifina/malaysia-law/{item["ref"]}/{item["path"]}'
        with urllib.request.urlopen(url,timeout=30) as r:raw=r.read()
    text=raw.decode('utf-8'); actual=blob_hash(text)
    if actual!=item['sha']:raise ValueError(f'blob hash mismatch: {item["name"]}: {actual} != {item["sha"]}')
    return text

def mutation_experiment(base, ops):
    """Probe missing and duplicated anchors in the actual scoped pre-operation text."""
    outcomes=[]; text=base
    for op in ops:
        try:out,status=apply_operation(text,op)
        except Blocked:break
        if status=='applied' and op.kind in {'replace','delete','insert_after'}:
            altered=replace(op,old='ZZZ_NONEXISTENT_AMENDMENT_ANCHOR_ZZZ')
            restored,r=replay(text,[altered]);outcomes.append({'type':'missing_anchor','detected':r['status']=='blocked' and restored==text})
            lo,hi=scope_bounds(text,op.scope);scope=text[lo:hi];idx=scope.find(op.old)
            duplicated=text[:lo]+scope[:idx]+op.old+' '+scope[idx:]+text[hi:]
            restored,r=replay(duplicated,[op]);outcomes.append({'type':'duplicate_anchor','detected':r['status']=='blocked' and restored==duplicated})
        text=out
    return outcomes

def run(manifest,repo=None,cache=None,as_of='2026-12-09'):
    day=date.fromisoformat(as_of);results=[];classifications=[];mutations=[]
    for case in manifest['cases']:
        a=read_source(case['amendment'],repo,cache); classifications.append({'amending_section':case['amending_section'],'category':classify(a)})
        old=read_source(case['old'],repo,cache); expected=read_source(case['expected'],repo,cache)
        target,ops,rejected=extract(a)
        if target!=case['target']:raise ValueError('wrong target')
        base=general_rename(old,target) if day>=date(2025,4,1) else old
        if day<date.fromisoformat(case['effective']):
            r={'status':'not_yet_effective','trace':[]};out=base
        else:out,r=replay(base,ops,rejected)
        compare=day>=date(2025,6,1) and r['status']=='applied'
        if compare: mutations.extend(mutation_experiment(base,ops))
        outcome='not_compared' if not compare else 'match' if comparison(out)==comparison(expected) else 'editorial_tombstone_only' if editorial_comparison(out)==editorial_comparison(expected) else 'mismatch'
        r.update({'amending_section':case['amending_section'],'target':target,'effective':case['effective'],'operations_extracted':len(ops),'comparison':outcome,'source_blobs':{k:case[k]['sha'] for k in ('amendment','old','expected')},'source_paths':{k:case[k]['path'] for k in ('amendment','old','expected')}})
        results.append(r)
    return {'as_of':as_of,'cases':results,'counts':dict(Counter(c['status'] for c in results)),'comparison_counts':dict(Counter(c['comparison'] for c in results)), 'extracted_operations':sum(c['operations_extracted'] for c in results),'executed_operations':sum(sum(t['status']=='applied' for t in c['trace']) for c in results),'mutations':{k:{'total':sum(m['type']==k for m in mutations),'detected':sum(m['type']==k and m['detected'] for m in mutations)} for k in ('missing_anchor','duplicate_anchor')},'scope':'selected PDPA English text patches, not authoritative law; dates from P.U.(B) 522/2024'}

class Tests(unittest.TestCase):
    def test_scope(self):
        s='9. (1) red word.\n(2) red word.\n(a) red word.\n(b) red word.'
        op=Operation('replace',('subsection:2','paragraph:a'),'red','blue');out,_=apply_operation(s,op);self.assertEqual(out.count('blue'),1);self.assertIn('(a) blue',out)
    def test_atomic(self):
        s='red';out,r=replay(s,[Operation('replace',old='red',new='blue'),Operation('delete',old='absent')]);self.assertEqual(out,s);self.assertEqual(r['status'],'blocked')
    def test_nonunique(self):self.assertEqual(replay('red red',[Operation('delete',old='red')])[1]['status'],'blocked')
    def test_boundary(self):self.assertEqual(replay('provides',[Operation('delete',old='provide')])[1]['status'],'blocked')
    def test_unsupported(self):self.assertEqual(replay('a',[Operation('delete',old='a')],['unsupported'])[1]['status'],'unsupported')
    def test_global_rename(self):self.assertEqual(general_rename('Data User Forums; data users; data user.',21),'Data Controller Forums; data controllers; data controller.');self.assertEqual(general_rename('data user',9),'data user')
    def test_insert_unit(self):
        s='5. (1) red.\n(a) orange.\n(2) yellow.';o=Operation('insert_unit',('subsection:1',),new='(1a) green.',marker='1A');self.assertIn('(1A) green.\n(2)',apply_operation(s,o)[0])
    def test_nested_extract(self):
        a='# Section 1\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1)—\n\n(i) in paragraph (a), by substituting for the word “old” the word “new”; and\n\n(b) in subsection (2), by deleting the words “old words”.';target,ops,errors=extract(a);self.assertEqual((target,errors),('9',[]));self.assertEqual(ops[0].scope,('subsection:1','paragraph:a'));self.assertEqual(ops[1].scope,('subsection:2',))
    def test_direct_delete(self):self.assertEqual(extract('# H\n\n10. Paragraph 48(e) of the principal Act is deleted.')[1],[Operation('delete_unit',('paragraph:e',))])
    def test_language(self):self.assertEqual(apply_operation('old',Operation('replace',old='old',new='new',language='ms')),('old','skipped_other_language'))
    def test_scope_nonunique(self):self.assertEqual(replay('(a) red\n(a) red',[Operation('delete',('paragraph:a',),old='red')])[1]['status'],'blocked')
    def test_editorial(self):self.assertEqual(editorial_comparison('(e) (Deleted by Act A1727);'),editorial_comparison('(e) (Deleted by Act A1727).'))
    def test_overlapping_anchors_all_word_operations(self):
        # A second valid start inside the first match is still ambiguity.
        # Use the normal extraction and transaction entry points.
        for directive,kind in [
            ('by substituting for the words “red red” the word “blue”','replace'),
            ('by deleting the words “red red”','delete'),
            ('by inserting after the words “red red” the word “blue”','insert_after'),
        ]:
            with self.subTest(kind=kind):
                a='# H\n\n1. Subsection 9(1) of the principal Act is amended '+directive+'.'
                target,ops,errors=extract(a)
                self.assertEqual((target,errors,len(ops),ops[0].kind),('9',[],1,kind))
                s='9. (1) red red red.\n(2) red red.'
                out,receipt=replay(s,ops,errors)
                self.assertEqual(out,s)
                self.assertEqual(receipt['status'],'blocked')
                self.assertEqual(receipt['trace'][-1]['status'],'ambiguous_anchor:2')

    def test_overlap_unicode_and_literal_metacharacters(self):
        for pattern,text in [
            ('茶 茶','茶 茶 茶'),
            ('é é','é é é'),
            ('[x] [x]','[x] [x] [x]'),
            ('a+a','a+a+a'),
            ('.*.*','.*.*.*'),
        ]:
            with self.subTest(pattern=pattern):
                out,receipt=replay(text,[Operation('replace',old=pattern,new='ok')])
                self.assertEqual(out,text)
                self.assertEqual(receipt['status'],'blocked')
                self.assertEqual(receipt['trace'][-1]['status'],'ambiguous_anchor:2')

    def test_unique_literal_operations_preserve_siblings(self):
        for kind,replacement in [('replace','blue'),('delete',''),('insert_after','red red blue')]:
            with self.subTest(kind=kind):
                s='9. (1) red red.\n(2) red red.\n(3) red red red.'
                out,receipt=replay(s,[Operation(kind,('subsection:1',),'red red','blue')])
                self.assertEqual(out,'9. (1) '+replacement+'.\n(2) red red.\n(3) red red red.')
                self.assertEqual(receipt['status'],'applied')
                self.assertEqual(receipt['trace'][-1]['status'],'applied')
        for token in ('[x] [x]','茶 茶','a+a','.*.*'):
            self.assertEqual(apply_operation(token,Operation('replace',old=token,new='blue')),
                             ('blue','applied'))

    def test_overlap_respects_word_boundary(self):
        # A textual second start within a neighboring word is not a valid hit.
        for text,old,expected in [
            ('red red redx','red red','blue redx'),
            ('xred red red','red red','xred blue'),
            ('é é é_','é é','blue é_'),
            ('茶 茶 茶尾','茶 茶','blue 茶尾'),
            ('red red red','red red red','blue'),
            ('x [x] [x] y','[x] [x]','x blue y'),
            ('red red_red','red red',None),
            ('ééé','éé',None),
        ]:
            with self.subTest(old=old,text=text):
                out,receipt=replay(text,[Operation('replace',old=old,new='blue')])
                if expected is None:
                    self.assertEqual(out,text)
                    self.assertEqual(receipt['trace'][-1]['status'],'missing_anchor:0')
                else:
                    self.assertEqual(out,expected)
                    self.assertEqual(receipt['status'],'applied')

    def test_overlap_rollback_after_prior_operation(self):
        s='9. (1) green.\n(2) red red red.\n(3) red red.'
        ops=[Operation('replace',('subsection:1',),'green','blue'),
             Operation('insert_after',('subsection:2',),'red red','yellow')]
        out,receipt=replay(s,ops)
        self.assertEqual(out,s)
        self.assertEqual(receipt['status'],'blocked')
        self.assertEqual([x['status'] for x in receipt['trace']],['applied','ambiguous_anchor:2'])

    def test_literal_match_all_distinct_starts_against_oracle(self):
        # Independent finite synthetic oracle: literal startswith plus exactly
        # the pre-existing Unicode word-boundary convention (alnum or "_").
        from itertools import product
        alphabet=('a','é','_','*',' ')
        texts=[''.join(xs) for n in range(5) for xs in product(alphabet,repeat=n)]
        patterns=[''.join(xs) for n in (1,2) for xs in product(alphabet,repeat=n)]
        def word(c):return c.isalnum() or c=='_'
        total=0; statuses=Counter()
        for text in texts:
            for pattern in patterns:
                starts=[i for i in range(len(text))
                        if text.startswith(pattern,i)
                        and not (pattern[0].isalnum() and i>0 and word(text[i-1]))
                        and not (pattern[-1].isalnum() and i+len(pattern)<len(text)
                                 and word(text[i+len(pattern)]))]
                out,receipt=replay(text,[Operation('replace',old=pattern,new='!')])
                total+=1
                if len(starts)==1:
                    i=starts[0]
                    self.assertEqual((out,receipt['status']),
                                     (text[:i]+'!'+text[i+len(pattern):],'applied'))
                    statuses['unique']+=1
                else:
                    expected='missing_anchor:0' if not starts else 'ambiguous_anchor:'+str(len(starts))
                    self.assertEqual((out,receipt['status'],receipt['trace'][-1]['status']),
                                     (text,'blocked',expected))
                    statuses['missing' if not starts else 'ambiguous']+=1
        self.assertEqual(total,23430)
        self.assertGreater(statuses['unique'],0)
        self.assertGreater(statuses['missing'],0)
        self.assertGreater(statuses['ambiguous'],0)

    def test_position_qualifier_is_not_plain_replacement(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (2)—\n\n(i) in paragraph (a), by substituting for the word “old” at the end of the paragraph a full stop.'
        target,ops,errors=extract(a)
        self.assertEqual((target,errors,len(ops)),('9',[],1))
        self.assertEqual(ops[0],Operation('replace',('subsection:2','paragraph:a'),'old','.',at_paragraph_end=True))
        s='9. (1) red.\n(2) other.\n(a) red old words.\n(b) old'
        out,r=replay(s,ops,errors)
        self.assertEqual((out,r['status'],r['trace'][-1]['status']),(s,'blocked','anchor_not_at_paragraph_end'))
        # Same words with no positional qualifier still use ordinary matching.
        _,plain,e=extract(a.replace('at the end of the paragraph a full stop','the word “.”'))
        self.assertEqual(e,[])
        self.assertFalse(plain[0].at_paragraph_end)
        out,r=replay(s,plain,e)
        self.assertEqual((out,r['status']),(s.replace('(a) red old','(a) red .'),'applied'))

    def test_terminal_qualifier_punctuation_whitespace_and_siblings(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1)—\n\n(i) in paragraph (a), by substituting for the words “; and” at the end of the paragraph a full stop.'
        _,ops,e=extract(a)
        self.assertEqual(e,[])
        self.assertTrue(ops[0].at_paragraph_end)
        for suffix in ('',' ','  \n','\n\n','\t\r\n'):
            with self.subTest(suffix=suffix):
                tail='\n(b) sibling; and\n(2) same; and'
                s='9. (1) text.\n(a) clause; and'+suffix+tail
                out,r=replay(s,ops,e)
                self.assertEqual(out,'9. (1) text.\n(a) clause.'+suffix+tail)
                self.assertEqual(r['status'],'applied')
                self.assertEqual(r['trace'][-1]['kind'],'replace')
        # Punctuation not part of the exact anchor cannot be ignored.
        s='9. (1) text.\n(a) clause; and.\n(b) sibling; and'
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status'],r['trace'][-1]['status']),(s,'blocked','anchor_not_at_paragraph_end'))

    def test_terminal_qualifier_keeps_whole_scope_uniqueness(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in paragraph (a), by substituting for the word “old” at the end of the paragraph a full stop.'
        _,ops,e=extract(a)
        self.assertEqual(e,[])
        for fragment,expected in [('old old','ambiguous_anchor:2'),('other','missing_anchor:0'),('older','missing_anchor:0')]:
            with self.subTest(fragment=fragment):
                s='9. intro.\n(a) '+fragment+'\n(b) old'
                out,r=replay(s,ops,e)
                self.assertEqual((out,r['status'],r['trace'][-1]['status']),(s,'blocked',expected))

    def test_end_directives_require_explicit_paragraph_scope(self):
        s='9. (1) red.\n(2) old'
        for directive in [
            'by substituting for the word “old” at the end of the paragraph a full stop.',
            'by inserting the word “new” at the end of the paragraph.',
        ]:
            with self.subTest(directive=directive):
                a='# H\n\n1. Subsection 9(2) of the principal Act is amended '+directive
                target,ops,e=extract(a)
                self.assertEqual((target,ops),('9',[]))
                self.assertEqual(e,['end-of-paragraph directive lacks explicit paragraph scope'])
                out,r=replay(s,ops,e)
                self.assertEqual((out,r['status']),(s,'unsupported'))
        for op in [Operation('append',('subsection:2',),new='new'),
                   Operation('replace',('subsection:2',),'old','.',at_paragraph_end=True)]:
            out,r=replay(s,[op])
            self.assertEqual((out,r['status'],r['trace'][-1]['status']),(s,'blocked','missing_paragraph_scope'))

    def test_end_append_preserves_explicit_paragraph_scope(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (2)—\n\n(i) in paragraph (a), by inserting the word “new” at the end of the paragraph.'
        _,ops,e=extract(a)
        self.assertEqual((ops,e),([Operation('append',('subsection:2','paragraph:a'),new='new')],[]))
        s='9. (1) red.\n(2) other.\n(a) old\n(b) sibling'
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status']),('9. (1) red.\n(2) other.\n(a) old new\n(b) sibling','applied'))

    def test_terminal_qualifier_rollback_across_extracted_operations(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), by substituting for the word “green” the word “blue”; and\n\n(b) in subsection (2)—\n\n(i) in paragraph (a), by substituting for the word “old” at the end of the paragraph a full stop.'
        _,ops,e=extract(a)
        self.assertEqual((len(ops),e),(2,[]))
        s='9. (1) green.\n(2) other.\n(a) old words.\n(b) old'
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status']),(s,'blocked'))
        self.assertEqual([x['status'] for x in r['trace']],['applied','anchor_not_at_paragraph_end'])

    def test_nested_roman_label_is_not_typed_paragraph(self):
        s='9. (1) text.\n(a) parent.\n(i) child old.\n(ii) child two.\n(b) sibling.'
        for directive,label,kind in [
            ('in paragraph (i), by substituting for the word “old” the word “new”.','i','replace'),
            ('in paragraph (ii), by substituting for the word “two” the word “new”.','ii','replace'),
            ('by deleting paragraph (i).','i','delete_unit'),
            ('by inserting after paragraph (i) the following paragraph:\n\n“(j) synthetic payload.”','i','insert_unit'),
        ]:
            with self.subTest(directive=directive):
                a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), '+directive
                target,ops,e=extract(a)
                self.assertEqual((target,e,len(ops),ops[0].kind,ops[0].scope),
                                 ('9',[],1,kind,('subsection:1','paragraph:'+label)))
                out,r=replay(s,ops,e)
                self.assertEqual((out,r['status'],r['trace'][-1]['status']),
                                 (s,'blocked','nested_roman_paragraph_label:paragraph:'+label))

    def test_plain_and_contiguous_alphabetic_paragraphs_preserved(self):
        fixtures=[
            ('a','9. (1) text.\n(a) old.\n(b) old.','9. (1) text.\n(a) new.\n(b) old.'),
            ('i','9. (1) text.\n(h) old.\n(i) old.\n(j) old.','9. (1) text.\n(h) old.\n(i) new.\n(j) old.'),
            ('h','9. (1) text.\n(h) old.\n(i) old.\n(j) old.','9. (1) text.\n(h) new.\n(i) old.\n(j) old.'),
        ]
        for label,s,expected in fixtures:
            with self.subTest(label=label):
                a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), in paragraph ('+label+'), by substituting for the word “old” the word “new”.'
                _,ops,e=extract(a)
                self.assertEqual(e,[])
                out,r=replay(s,ops,e)
                self.assertEqual((out,r['status']),(expected,'applied'))

    def test_roman_children_remain_in_existing_parent_span(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), in paragraph (a), by substituting for the word “old” the word “new”.'
        _,ops,e=extract(a)
        s='9. (1) text.\n(a) parent.\n(i) child old.\n(ii) child two.\n(b) old.'
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status']),(s.replace('child old','child new'),'applied'))
        repeated=s.replace('(a) parent.','(a) parent old.')
        out,r=replay(repeated,ops,e)
        self.assertEqual((out,r['status'],r['trace'][-1]['status']),
                         (repeated,'blocked','ambiguous_anchor:2'))

    def test_ambiguous_roman_alphabetic_boundary_fails_closed(self):
        for tail in ('\n(ii) child two.\n(j) old.',''):
            s='9. (1) text.\n(h) parent old.\n(i) child old.'+tail
            for label in ('h','i'):
                with self.subTest(tail=tail,label=label):
                    a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), in paragraph ('+label+'), by substituting for the word “old” the word “new”.'
                    _,ops,e=extract(a)
                    self.assertEqual(e,[])
                    out,r=replay(s,ops,e)
                    self.assertEqual((out,r['status'],r['trace'][-1]['status']),
                                     (s,'blocked','ambiguous_roman_paragraph_boundary:paragraph:'+label))
        # Unaffected sibling after the uncertain interval remains editable.
        s='9. (1) text.\n(h) parent old.\n(i) child old.\n(ii) child two.\n(j) old.'
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), in paragraph (j), by substituting for the word “old” the word “new”.'
        _,ops,e=extract(a)
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status']),(s.replace('(j) old','(j) new'),'applied'))

    def test_roman_scope_does_not_relax_raw_label_uniqueness(self):
        s='9. (1) text.\n(a) parent.\n(i) child old.\n(ii) child two.\n(b) sibling.\n(h) another.\n(i) old.\n(j) old.'
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), in paragraph (i), by substituting for the word “old” the word “new”.'
        _,ops,e=extract(a)
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status'],r['trace'][-1]['status']),
                         (s,'blocked','nonunique_scope:paragraph:i:2'))

    def test_nested_roman_scope_rolls_back_prior_operation(self):
        a='# H\n\n1. Section 9 of the principal Act is amended—\n\n(a) in subsection (1), by substituting for the word “green” the word “blue”; and\n\n(b) in subsection (2), in paragraph (i), by substituting for the word “old” the word “new”.'
        _,ops,e=extract(a)
        self.assertEqual((len(ops),e),(2,[]))
        s='9. (1) green.\n(2) text.\n(a) parent.\n(i) child old.\n(ii) second child.\n(b) old.'
        out,r=replay(s,ops,e)
        self.assertEqual((out,r['status']),(s,'blocked'))
        self.assertEqual([x['status'] for x in r['trace']],['applied','nested_roman_paragraph_label:paragraph:i'])

    def test_mutations(self):
        r=mutation_experiment('9. (1) blue words.',[Operation('replace',('subsection:1',),'blue','red')]);self.assertEqual(len(r),2);self.assertTrue(all(x['detected'] for x in r))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--manifest',type=Path,default=HERE/'replay_manifest.json');p.add_argument('--repo',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--as-of',default='2026-12-09');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.self_test:unittest.main(argv=['scoped_replay.py'],verbosity=2)
    else:
        r=run(json.loads(a.manifest.read_text()),a.repo,a.cache,a.as_of);s=json.dumps(r,ensure_ascii=False,indent=2)+'\n';a.output.write_text(s) if a.output else print(s)
