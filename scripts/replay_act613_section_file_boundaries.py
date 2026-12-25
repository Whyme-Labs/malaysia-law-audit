#!/usr/bin/env python3
"""Ten exact, independently visually anchored EOF/successor roles; no source edits."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import replay_act613_header_census as base
import replay_act613_footnote_boundaries as foot

# Exact held occurrence -> ordinary separately pinned successor and odd PDF page.
SPECS = {
    ('s-005.md',21,234): ('s-006.md',23,'6002874876b2785c1bf4202de90829127439a1cd'),
    ('s-014-a.md',17,152): ('s-015.md',35,'ac80a0e2fdc949cd810e257c4d5a14086d8b1a2f'),
    ('s-016.md',59,351): ('s-017.md',39,'56ef8df49f263cb9bfd0536c0d5144578d2b7130'),
    ('s-038.md',3,396): ('s-039.md',65,'bb12e796cdaa06c1a729b24e2ca33e9d55347f24'),
    ('s-055.md',37,75): ('s-056.md',89,'e84c833e79af4217b3957a3020c1411431d0c50c'),
    ('s-056-a.md',3,166): ('s-057.md',91,'f352f855aa7d75a548fa37fd864591d8e6fc8dfc'),
    ('s-066-d.md',25,193): ('s-066-e.md',105,'5897dd9f2249180e719435bc78791421e465c728'),
    ('s-066-h.md',9,299): ('s-066-i.md',109,'e15dca84125fe86c6f2d83f87824215553825a17'),
    ('s-083-d.md',35,127): ('s-083-e.md',129,'eafd4f939a855c64ecaa63e08009110b618d50ee'),
    ('s-090.md',3,73): ('s-091.md',133,'87cc88b490e6657cc664c125b3484098c64077ed'),
}
REMAINING = {('s-012-a.md',3,481),('s-021.md',21,236),('s-066.md',3,353)}
FOOT_RECEIPT='6b609fd72a4c201f0c384648801db912ba513f6632d5e01eda48dd0e9ec5d424'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def section_key(name):
    m=re.fullmatch(r's-(\d{3})(?:-([a-z]+))?\.md',name)
    need(m is not None,'unsupported section-file name')
    return int(m.group(1)),m.group(2) or ''


def label(name):
    n,s=section_key(name)
    return str(n)+s.upper()


def checked_successor(roster,source,successor):
    need(len(roster)==130 and len(set(roster))==130,'duplicate or missing section-file roster')
    keys=[section_key(n) for n in roster]
    need(len(set(keys))==130,'duplicate typed section identity')
    ordered=sorted(roster,key=section_key)
    need(source in ordered and successor in ordered,'missing source or successor role')
    i=ordered.index(source)
    need(i+1<len(ordered) and ordered[i+1]==successor,'not the exact typed successor role')


def split_section(raw,name):
    two=raw.decode('utf-8').split('\n\n',1)
    need(len(two)==2,'missing separately headed body')
    title=re.fullmatch(r'# Section '+re.escape(label(name))+r'\. (.+)',two[0])
    need(title is not None and title[1]!='(Deleted)','not an ordinary exact section heading')
    body=two[1]
    need(re.match(r'^'+re.escape(label(name))+r'\.[ \t]',body) is not None,'wrong section body opening')
    return title[1],body


def corpus_windows(key,source_raw,successor_name,successor_raw):
    source,line,cp=key
    wanted,_,sha=SPECS[key]
    need(successor_name==wanted and base.blob(successor_raw)==sha,'wrong pinned successor role or blob')
    text=source_raw.decode('utf-8'); lines=text.splitlines(keepends=True)
    need(1<=line<=len(lines) and lines[line-1][cp:cp+len(base.FRAGMENT)]==base.FRAGMENT,'wrong literal span')
    start=sum(map(len,lines[:line-1]))+cp
    need(not text[start+len(base.FRAGMENT):].strip(),'fragment not at exact section EOF')
    _,body=split_section(text[:start].encode(),source)
    heading,succ_body=split_section(successor_raw,successor_name)
    left=body.split();right=(heading+' '+succ_body).split()
    need(len(left)>=8 and len(right)>=32 and left[-1].endswith('.'),'short or incomplete ordinary boundary')
    return tuple(left[-16:]),tuple(right[:32]),tuple(heading.split())


def verify_page(key,windows,left_lines,right_lines):
    succ,page,_=SPECS[key];left,right,heading=windows
    need(re.fullmatch(rf'{page-1}\s+Laws of Malaysia\s+ACT 613',left_lines[0]) is not None,'wrong even page')
    need(re.fullmatch(rf'Anti-Money Laundering, Anti-Terrorism\s+{page}',right_lines[0]) is not None
         and ' '.join(right_lines[1:3])==base.FRAGMENT,'wrong following running header')
    need(tuple(' '.join(left_lines[1:]).split())[-len(left):]==left and
         tuple(' '.join(right_lines[3:]).split())[:32]==right,'extended exact left/right windows differ')
    openings=[i for i,s in enumerate(right_lines[3:],3) if re.match(r'^'+re.escape(label(succ))+r'\.[ \t]',s)]
    need(len(openings)==1 and openings[0] in (4,5),'wrong successor heading/body boundary')
    need(tuple(' '.join(right_lines[3:openings[0]]).split())==heading,'wrong printed successor heading')
    return left[-8:],right[:8]


def rec_key(row):
    return row['file'],row['line'],row['codepoints'][0]


def compare(rows,candidates,proposed):
    need(set(proposed)==set(SPECS),'missing or unexpected proposed boundary identity')
    before=base.match_rows(rows,candidates)
    adjusted=[dict(r,window=proposed[rec_key(r)]) if rec_key(r) in proposed else r for r in rows]
    after=base.match_rows(adjusted,candidates)
    new={};held=[]
    for a,b in zip(before,after):
        k=rec_key(a);need(rec_key(b)==k,'changed occurrence roster')
        if k not in SPECS:
            need(a==b,'old unique mapping or unrelated hold changed')
            if a['evidence_status']!='unique_two_sided_match':held.append(k)
            continue
        need(a['evidence_status']=='unresolved_no_exact_window' and not a['printed_match_candidates'],'not an old held row')
        need(b['evidence_status']=='unique_two_sided_match' and b['printed_match_candidates']==
             [{'page':SPECS[k][1],'role':'running_header_boundary'}],'new map ambiguous or wrong page/role')
        new[k]=b
    need(set(new)==set(SPECS) and set(held)==REMAINING,'unexpected new or remaining held set')
    headers=[r['printed_match_candidates'][0]['page'] for r in after if r['evidence_status']=='unique_two_sided_match'
             and r['printed_match_candidates'][0]['role']!='literal_inside_printed_page']
    need(len(headers)==len(set(headers))==60,'duplicate or lost physical header identity')
    return new,held


def refuse(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise ValueError('negative control accepted')


def controls(rows,candidates,proposed,inputs,roster,pages,extended):
    count=0
    for key,(source_raw,succ_raw) in inputs.items():
        source=key[0];succ,page,_=SPECS[key]
        refuse(corpus_windows,key,source_raw,succ,b'');count+=1
        refuse(corpus_windows,key,source_raw,source,succ_raw);count+=1
        refuse(corpus_windows,key,source_raw+b'body',succ,succ_raw);count+=1
        refuse(checked_successor,[n for n in roster if n!=succ],source,succ);count+=1
        refuse(checked_successor,roster+[succ],source,succ);count+=1
        wrong=pages[page-1].copy();wrong[3]+=' MUTATED'
        refuse(verify_page,key,extended[key],pages[page-2],wrong);count+=1
    e=next(k for k in SPECS if k[0]=='s-066-d.md');i=next(k for k in SPECS if k[0]=='s-066-h.md')
    refuse(corpus_windows,e,inputs[e][0],SPECS[e][0],inputs[i][1]);count+=1
    refuse(verify_page,e,extended[i],pages[103],pages[104]);count+=1
    five=next(k for k in SPECS if k[0]=='s-005.md');left=proposed[five][0]
    same_left=[(p,w) for p,role,w in candidates if role=='running_header_boundary' and w is not None and w[0]==left]
    need([p for p,_ in same_left]==[23,45],'expected same-left-tail ambiguity changed')
    wrong=dict(proposed);wrong[five]=next(w for p,w in same_left if p==45)
    refuse(compare,rows,candidates,wrong);count+=1
    wrong=pages[22][:3]+pages[44][3:]
    refuse(verify_page,five,extended[five],pages[21],wrong);count+=1
    wrong=dict(proposed);wrong.pop(five)
    refuse(compare,rows,candidates,wrong);count+=1
    duplicate=next(c for c in candidates if c[0]==23 and c[1]=='running_header_boundary')
    refuse(compare,rows,candidates+[duplicate],proposed);count+=1
    return count


def replay(pdf,corpus):
    previous=foot.replay(pdf,corpus)
    need(hashlib.sha256((json.dumps(previous,indent=2,sort_keys=True)+'\n').encode()).hexdigest()==FOOT_RECEIPT,
         'prior footnote receipt identity mismatch')
    rows=base.corpus_rows(corpus);pages=foot.page_lines(pdf)
    candidates=base.printed_candidates(pdf)+[foot.pair(n,pages[n-1],pages[n]) for n in foot.SPECS]
    need(len(candidates)==95,'unexpected printed candidate universe')
    folder=corpus/base.FOLDER;roster=[p.name for p in folder.glob('s-*.md')]
    row_by_key={rec_key(r):r for r in rows};inputs={};windows={};proposed={}
    for key,(succ,page,sha) in SPECS.items():
        checked_successor(roster,key[0],succ)
        source_raw=(folder/key[0]).read_bytes();succ_raw=(folder/succ).read_bytes()
        need(base.blob(source_raw)==row_by_key[key]['blob'],'wrong pinned source blob')
        inputs[key]=(source_raw,succ_raw)
        windows[key]=corpus_windows(key,source_raw,succ,succ_raw)
        proposed[key]=verify_page(key,windows[key],pages[page-2],pages[page-1])
    matched,held=compare(rows,candidates,proposed)
    cases=[]
    for key,row in matched.items():
        successor,page,sha=SPECS[key]
        cases.append({'occurrence':row,'preceding_physical_page':page-1,'following_physical_page':page,
                      'successor_file':successor,'successor_git_blob':sha,
                      'matched_left_body_words':len(windows[key][0]),'matched_right_heading_and_body_words':32,
                      'typed_section_successor_verified':True})
    tested=controls(rows,candidates,proposed,inputs,roster,pages,windows)
    return {'scope':'Ten specifically bounded EOF/printed header/successor roles only; no source mutation, scanner change, legal classification or IR promotion',
            'source_pdf_sha256':previous['source_pdf_sha256'],'corpus_revision':previous['corpus_revision'],
            'corpus_act_tree':previous['corpus_act_tree'],'original_mapping_fingerprint':previous['historical_mapping_fingerprint'],
            'prior_footnote_receipt_sha256':FOOT_RECEIPT,'original_literal_roster':65,
            'original_header_matches':45,'original_body_matches':2,'original_unresolved':18,
            'prior_footnote_matches':5,'prior_footnote_remaining_holds':13,
            'new_section_file_boundary_matches':len(cases),'remaining_held_by_both_supplements':len(held),
            'printed_candidate_count':len(candidates),'section_file_boundary_cases':cases,
            'remaining_held_identities':[{'file':f,'line':l,'codepoint_start':c} for f,l,c in held],
            'semantic_negative_controls_rejected':tested}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pdf',required=True,type=Path);p.add_argument('--corpus',required=True,type=Path)
    a=p.parse_args()
    try:result=replay(a.pdf.read_bytes(),a.corpus)
    except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError) as exc:
        print(f'Act 613 section-file boundary replay refused: {exc}',file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0


if __name__=='__main__':sys.exit(main())
