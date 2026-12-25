#!/usr/bin/env python3
"""Three explicit hierarchy/marker source roles; no source edits or legal finding."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
import replay_act613_header_census as base
import replay_act613_footnote_boundaries as foot
import replay_act613_section_file_boundaries as eof

PRIOR='1e3a1a2d7fc97367a95df4ffef2fd5c3dcbed1917e3cca46a5da1373baacd491'
PART_ROLE='running_header_with_separately_retained_part_hierarchy'
# successor, exact blob, physical odd page, end of Part block, Part label,
# arrangement page and block bounds, normalised Part title hash, body star.
PARTS={
 ('s-012-a.md',3,481): ('s-013.md','96f329b7c204d1fb11e56cc387f9c776ac5daed6',31,5,'IV',4,5,7,'1d0ca20d82687e7c8156cc73396222c1a0bf2ea053cba03b39ad5f6eda1230c1',False),
 ('s-066.md',3,353): ('s-066-a.md','4fc6b502a993ad2587c1c44a81d33f89833f91ed',99,7,'VIA',7,3,6,'cc9451cf3f94f1d4d8370011d99ee2e05dd44a3523936ad037f3438faf43c37f',True),
}
MARKER=('s-021.md',21,236)
MARKERS=(('s-022.md','e27920a568311fd34b49fe0879f7b6384d10f01a','A1761'),('s-023.md','684f81a6babab1ddbd313688c204e67f14a9bb1b','A1467'))
FOLLOW=('s-024.md','c68626c388ef5b338321c03a2924ee5d8bf561d8')
need=eof.need

def flat(s):return ' '.join(s.split())
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def key(row):return row['file'],row['line'],row['codepoints'][0]
def split(raw,name,star=False,deleted=False):
    two=raw.decode().split('\n\n',1);lab=eof.label(name)
    need(len(two)==2,'missing section separator')
    m=re.fullmatch(r'# Section '+re.escape(lab)+r'\. (.+)',two[0]);need(m is not None,'wrong typed heading')
    need((m[1]=='(Deleted)')==deleted,'wrong ordinary/deleted title role')
    need(re.match(r'^'+(r'\*' if star else '')+re.escape(lab)+r'\.[ \t]',two[1]) is not None,'wrong typed body label or star')
    return m[1],two[1]

def source_left(raw,k):
    name,line,cp=k;text=raw.decode();lines=text.splitlines(keepends=True)
    need(1<=line<=len(lines) and lines[line-1][cp:cp+len(base.FRAGMENT)]==base.FRAGMENT,'wrong EOF span')
    start=sum(map(len,lines[:line-1]))+cp;need(not text[start+len(base.FRAGMENT):].strip(),'not EOF')
    title,body=split(text[:start].encode(),name);words=body.split();need(len(words)>=16 and words[-1].endswith('.'),'short/incomplete source body')
    return title,tuple(words[-16:])

def header(page,left,right):
    need(re.fullmatch(rf'{page-1}\s+Laws of Malaysia\s+ACT 613',left[0]) is not None,'wrong even page')
    need(re.fullmatch(rf'Anti-Money Laundering, Anti-Terrorism\s+{page}',right[0]) is not None and ' '.join(right[1:3])==base.FRAGMENT,'wrong odd header')

def part_input(k,source_raw,succ_raw,succ_name):
    name,sha,*_,star=PARTS[k];need(succ_name==name and base.blob(succ_raw)==sha,'wrong Part successor role/blob')
    title,left=source_left(source_raw,k);nxt,body=split(succ_raw,name,star);right=tuple((nxt+' '+body).split()[:32]);need(len(right)==32,'short successor body')
    return title,left,nxt,right

def part_page(k,inp,pages):
    name,_,page,cut,part,toc,a,b,pin,star=PARTS[k];title,left,nxt,right=inp;prev=pages[page-2];following=pages[page-1];arr=pages[toc-1]
    header(page,prev,following)
    # Preserve and check the entire hierarchy, not fabricate it from corpus or silently erase it.
    body_part=flat(' '.join(following[3:cut]));toc_part=flat(' '.join(arr[a:b]))
    need(following[3]=='PART '+part and arr[a]=='PART '+part and body_part==toc_part and digest(body_part)==pin,'erased, changed or reordered Part hierarchy')
    source_entry=eof.label(k[0])+'. '+title;next_entry=eof.label(name)+'. '+nxt
    if part=='IV':need(flat(arr[a-1])==source_entry and flat(arr[b])==next_entry,'wrong arrangement neighbours')
    else:need(toc==7 and flat(pages[5][-1])==source_entry and arr[b]=='Section' and flat(arr[b+1])==next_entry,'wrong cross-arrangement-page neighbours')
    need(tuple(' '.join(prev[1:]).split())[-16:]==left,'wrong exact left body')
    need(flat(following[cut])==nxt and re.match(r'^'+(r'\*' if star else '')+re.escape(eof.label(name))+r'\.[ \t]',following[cut+1]),'wrong subsequent section heading/body')
    prefix=tuple(body_part.split())+right
    need(tuple(' '.join(following[3:]).split())[:len(prefix)]==prefix,'complete retained hierarchy and body prefix differs')
    return (page,PART_ROLE,(left[-8:],right[:8])),{'part':part,'heading_sha256':pin,'heading_word_count':len(body_part.split()),'body_heading_physical_page':page,'body_nonempty_lines_1_based':[4,cut],
      'arrangement_page':toc,'arrangement_nonempty_lines_1_based':[a+1,b],'preceding_arrangement_entry_page':4 if part=='IV' else 6,'following_arrangement_entry_page':toc,
      'role':'separately retained printed hierarchy and arrangement, not corpus provision words','left_body_words':16,'right_successor_heading_and_body_words':32}

def marker_input(source_raw,files):
    required=[n for n,_,_ in MARKERS]+[FOLLOW[0]];need(list(files)==required,'missing, duplicated or reordered marker roles')
    title,left=source_left(source_raw,MARKER);bodies=[]
    for n,sha,a in MARKERS:
        raw=files[n];need(base.blob(raw)==sha,'wrong marker blob');_,body=split(raw,n,deleted=True);w=tuple(body.split())
        need(flat(body)==f'{eof.label(n)}. (Deleted by Act {a}).' and len(w)==5,'wrong whole deletion marker role');bodies.append(w)
    raw=files[FOLLOW[0]];need(base.blob(raw)==FOLLOW[1],'wrong final successor blob');nxt,body=split(raw,FOLLOW[0],star=True)
    right=tuple((nxt+' '+body).split()[:32]);need(len(right)==32,'short post-marker body');return title,left,tuple(bodies),nxt,right

def marker_page(inp,pages):
    title,left,bodies,nxt,right=inp;prev=pages[43];following=pages[44];arr=pages[3];header(45,prev,following)
    need(flat(arr[17])=='21. '+title and flat(arr[18])=='22. (Deleted)' and flat(arr[19])=='23. (Deleted)' and flat(arr[20])=='24. '+nxt,'wrong arrangement marker roles')
    need(tuple(' '.join(prev[1:]).split())[-16:]==left,'wrong left body')
    need(tuple(following[3].split())==bodies[0] and tuple(following[4].split())==bodies[1],'erased, swapped or changed complete distinct marker')
    need(flat(following[5])==nxt and re.match(r'^\*24\.[ \t]',following[6]),'wrong starred section opening')
    prefix=bodies[0]+bodies[1]+right;need(tuple(' '.join(following[3:]).split())[:len(prefix)]==prefix,'wrong complete marker-plus-successor prefix')
    return (left[-8:],(bodies[0]+bodies[1])[:8]),{'left_body_words':16,'right_marker_words':10,'following_heading_and_body_words':32,'marker_page':45,'marker_nonempty_lines_1_based':[4,5],'arrangement_page':4,'arrangement_nonempty_lines_1_based':[18,21]}

def compare(rows,prior,expanded,proposed):
    need(set(proposed)==set(PARTS)|{MARKER},'wrong supplemental roster');before=base.match_rows(rows,prior)
    after=base.match_rows([dict(r,window=proposed[key(r)]) if key(r) in proposed else r for r in rows],expanded);out={}
    for a,b in zip(before,after):
        k=key(a);need(key(b)==k,'changed occurrence roster')
        if k not in proposed:need(a==b,'old or unrelated role changed');continue
        need(a['evidence_status']=='unresolved_no_exact_window' and not a['printed_match_candidates'],'not a prior held row')
        wanted={'page':PARTS[k][2],'role':PART_ROLE} if k in PARTS else {'page':45,'role':'running_header_boundary'}
        need(b['evidence_status']=='unique_two_sided_match' and b['printed_match_candidates']==[wanted],'new exact role ambiguous or wrong page');out[k]=b
    headers=[r['printed_match_candidates'][0]['page'] for r in after if r['evidence_status']=='unique_two_sided_match' and r['printed_match_candidates'][0]['role']!='literal_inside_printed_page']
    need(len(out)==3 and len(headers)==len(set(headers))==63 and all(r['evidence_status']=='unique_two_sided_match' for r in after),'unexpected layout-role census');return out

def controls(pages,parts,part_raw,marker_in,marker_raw,rows,candidates,expanded,proposed):
    n=0
    def reject(fn,*args):
        nonlocal n;eof.refuse(fn,*args);n+=1
    def changed(pg,i,replacement):
        copy=[p.copy() for p in pages];copy[pg-1][i]=replacement;return copy
    for k,inp in parts.items():
        succ,_,page,cut,_,toc,a,b,_,_=PARTS[k]
        for pg,i in [(page,3),(page,4),(toc,a),(toc,a+1),(page,cut),(page,cut+1)]:reject(part_page,k,inp,changed(pg,i,'MUTATED'))
        copy=[p.copy() for p in pages];copy[page-1][3],copy[page-1][4]=copy[page-1][4],copy[page-1][3];reject(part_page,k,inp,copy)
        copy=[p.copy() for p in pages];del copy[page-1][3:cut];reject(part_page,k,inp,copy)
        reject(part_input,k,part_raw[k][0],b'',succ)
    p,q=list(PARTS);reject(part_input,p,part_raw[p][0],part_raw[q][1],PARTS[p][0])
    files=marker_raw[1];names=list(files);reject(marker_input,marker_raw[0],dict(reversed(list(files.items()))));reject(marker_input,marker_raw[0],{k:v for k,v in files.items() if k!=names[1]})
    swapped=dict(files);swapped[names[0]],swapped[names[1]]=swapped[names[1]],swapped[names[0]];reject(marker_input,marker_raw[0],swapped)
    reject(marker_page,marker_in,changed(45,3,''));reject(marker_page,marker_in,changed(45,4,pages[44][3]));copy=[p.copy() for p in pages];copy[44][3],copy[44][4]=copy[44][4],copy[44][3];reject(marker_page,marker_in,copy)
    reject(marker_page,marker_in,changed(45,6,pages[44][6].lstrip('*')));reject(marker_page,marker_in,changed(4,18,'23. (Deleted)'))
    hits=[(p,w) for p,role,w in candidates if role=='running_header_boundary' and w is not None and w[0]==proposed[MARKER][0]];need([p for p,_ in hits]==[23,45],'same-left ambiguity changed')
    wrong=dict(proposed);wrong[MARKER]=hits[0][1];reject(compare,rows,candidates,expanded,wrong)
    wrong=dict(proposed);wrong.pop(MARKER);reject(compare,rows,candidates,expanded,wrong)
    reject(compare,rows,candidates,expanded+[expanded[-1]],proposed);reject(compare,rows,candidates,expanded[:-1],proposed)
    return n

def replay(pdf,corpus):
    previous=eof.replay(pdf,corpus);need(digest(json.dumps(previous,indent=2,sort_keys=True)+'\n')==PRIOR,'prior section-file receipt identity mismatch')
    pages=foot.page_lines(pdf);rows=base.corpus_rows(corpus);folder=corpus/base.FOLDER;roster=[p.name for p in folder.glob('s-*.md')];indexed={key(r):r for r in rows}
    candidates=base.printed_candidates(pdf)+[foot.pair(n,pages[n-1],pages[n]) for n in foot.SPECS];need(len(candidates)==95,'wrong prior candidate universe')
    ordinary={}
    for k,(succ,page,sha) in eof.SPECS.items():
        eof.checked_successor(roster,k[0],succ);raw=(folder/k[0]).read_bytes();nxt=(folder/succ).read_bytes();need(base.blob(raw)==indexed[k]['blob'] and base.blob(nxt)==sha,'old ordinary pin changed')
        ordinary[k]=eof.verify_page(k,eof.corpus_windows(k,raw,succ,nxt),pages[page-2],pages[page-1])
    eof.compare(rows,candidates,ordinary);prior_rows=[dict(r,window=ordinary[key(r)]) if key(r) in ordinary else r for r in rows]
    proposed={};extra=[];infos={};parts={};part_raw={}
    for k,(succ,sha,*_) in PARTS.items():
        eof.checked_successor(roster,k[0],succ);raw=(folder/k[0]).read_bytes();nxt=(folder/succ).read_bytes();need(base.blob(raw)==indexed[k]['blob'] and base.blob(nxt)==sha,'Part roles pin mismatch')
        inp=part_input(k,raw,nxt,succ);parts[k]=inp;part_raw[k]=(raw,nxt);new,info=part_page(k,inp,pages);extra.append(new);proposed[k]=new[2];infos[k]=info
    source=(folder/MARKER[0]).read_bytes();need(base.blob(source)==indexed[MARKER]['blob'],'marker source pin mismatch');names=[n for n,_,_ in MARKERS]+[FOLLOW[0]]
    for a,b in zip([MARKER[0]]+names,names):eof.checked_successor(roster,a,b)
    files={n:(folder/n).read_bytes() for n in names};marker_in=marker_input(source,files);proposed[MARKER],infos[MARKER]=marker_page(marker_in,pages)
    expanded=candidates+extra;need(len(expanded)==97,'wrong expanded candidate universe');matched=compare(prior_rows,candidates,expanded,proposed)
    outcomes=[]
    for k,row in matched.items():
        item={'occurrence':row,'separately_bound_printed_roles':infos[k]}
        if k in PARTS:item['corpus_successor']={'file':PARTS[k][0],'git_blob':PARTS[k][1]}
        else:item['distinct_successors']=[{'file':n,'git_blob':s,'printed_amendment':a} for n,s,a in MARKERS]+[{'file':FOLLOW[0],'git_blob':FOLLOW[1],'role':'separate starred ordinary section'}]
        outcomes.append(item)
    tested=controls(pages,parts,part_raw,marker_in,(source,files),prior_rows,candidates,expanded,proposed)
    return {'scope':'Three explicit source-layout roles only; hierarchy and markers retained; no corpus edit, scanner change, legal classification or IR promotion','source_pdf_sha256':previous['source_pdf_sha256'],'corpus_revision':previous['corpus_revision'],'corpus_act_tree':previous['corpus_act_tree'],'original_mapping_fingerprint':previous['original_mapping_fingerprint'],'prior_footnote_receipt_sha256':previous['prior_footnote_receipt_sha256'],'prior_section_file_receipt_sha256':PRIOR,'original_literal_roster':65,'original_header_matches':45,'original_body_matches':2,'original_unresolved':18,'prior_footnote_matches':5,'prior_section_file_matches':10,'new_explicit_part_roles':2,'new_two_marker_role':1,'remaining_held_under_explicit_supplements':0,'retained_and_supplemental_candidate_count':97,'new_cases':outcomes,'semantic_negative_controls_rejected':tested}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pdf',required=True,type=Path);p.add_argument('--corpus',required=True,type=Path);a=p.parse_args()
    try:result=replay(a.pdf.read_bytes(),a.corpus)
    except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError) as exc:
        print(f'Act 613 structural boundary replay refused: {exc}',file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0

if __name__=='__main__':sys.exit(main())
