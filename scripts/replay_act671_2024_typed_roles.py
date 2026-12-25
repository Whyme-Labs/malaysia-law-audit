#!/usr/bin/env python3
"""Exact 2024 AGC source-role checks for Act 671 issue #149, not legal effect."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF_SHA='a37182b2a1532511561bbd269e7058dce658c56086c58087271d810bdb4c3fb9'
REV='e2e0370cae38ddf8a944581bbabdbce4c56377a6'
FOLDER='acts/2007/671-capital-markets-and-services'
PINS={
 's-214.md':'834b0dfb6bcb24e5d7ea22e5b78a658d970cfd93',
 's-214-a.md':'261b807bbe779b2be7cb447bb880063aee0634d8',
 's-256-p.md':'de593da313b3c46a24fe11bcce8dc2e52556e6a5',
 's-256-q.md':'6f998ca53386af5d1876cbee38f9c4f56d722f2c',
}
PHYSICAL=(311,312,313,314,390,391,392,393)

def need(ok,msg):
    if not ok:raise ValueError(msg)

def flat(s):return ' '.join(s.split())
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def blob(raw):return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

def one(text,pattern,label):
    hits=list(re.finditer(pattern,text,re.M));need(len(hits)==1,label+' missing or ambiguous');return hits[0]

def marker(n):return rf'^[ \t]*\({n}\)[ \t]+'

def bounded(text,start,end,label):
    a=one(text,start,label+' start');b=one(text,end,label+' end') if end else None
    stop=b.start() if b else len(text);need(a.start()<stop,label+' wrong order');return text[a.start():stop]

def pin_corpus(corpus):
    got=subprocess.run(['git','-C',str(corpus),'rev-parse','HEAD'],capture_output=True,check=True,timeout=30).stdout.decode().strip()
    need(got==REV,'wrong corpus checkout revision');out={}
    for n,h in PINS.items():
        raw=(corpus/FOLDER/n).read_bytes();need(blob(raw)==h,'wrong corpus blob role: '+n);out[n]=raw.decode()
    return out

def pages(pdf):
    need(pdf.startswith(b'%PDF-') and len(pdf)==3387784 and hashlib.sha256(pdf).hexdigest()==PDF_SHA,'wrong exact 2024 AGC PDF')
    raw=subprocess.run(['pdftotext','-layout','-enc','UTF-8','-','-'],input=pdf,capture_output=True,check=True,timeout=60).stdout.decode()
    ps=raw.removesuffix('\f').split('\f');need(len(ps)==607,'wrong exact page count')
    cover=flat(ps[0]);need('Act 671 CAPITAL MARKETS AND SERVICES ACT 2007 As at 5 February 2024' in cover and 'NOT AN AUTHENTIC TEXT' in cover,'wrong cover role')
    return {n:ps[n-1] for n in PHYSICAL}

def page_header(text,n):
    p=rf'^[ \t]*Capital Markets and Services[ \t]+{n}[ \t]*$' if n%2 else rf'^[ \t]*{n}[ \t]+Laws of Malaysia[ \t]+ACT 671[ \t]*$'
    one(text,p,f'p{n} header')

def root(text,number,heading):
    h=one(text,rf'^[ \t]*{heading}[ \t]*$',number+' heading')
    r=one(text,rf'^[ \t]*{number}\.[ \t]+\(1\)[ \t]+',number+' principal opening')
    need(h.start()<r.start(),number+' heading/root order');return r

def corpus_clause(corpus,file,start,end):return flat(bounded(corpus[file],start,end,file))

def check(ps,c):
    need(set(ps)==set(PHYSICAL),'wrong selected page roster')
    for p,t in ps.items():page_header(t,p)
    # Actual section opening and next subsection delimiters; never use contents entries.
    a=root(ps[311],'214','Grant of approval');b=root(ps[312],'214A','Refusal of an application')
    need(a.start()<one(ps[311],marker(3),'s214(3)').start(),'section 214 owner mismatch')
    need(b.start()>one(ps[312],marker(5),'prior s214(5)').start(),'section 214A owner mismatch')
    target1=flat(bounded(ps[311],marker(3),marker(4),'214(3)'))
    need(target1==corpus_clause(c,'s-214.md',marker(3),marker(4)) and target1.startswith('(3) No person can '),'214(3) bounded actor role mismatch')
    need(one(ps[313],marker(3),'214A(3)').start()<one(ps[313],marker(4),'214A(4)').start(),'214A parent boundary mismatch')
    need(one(ps[314],marker(5),'214A(5)').start()<one(ps[314],marker(6),'214A(6)').start(),'214A next-page boundary mismatch')
    parent=bounded(ps[313],marker(4),None,'214A(4)')
    need(flat(parent)==corpus_clause(c,'s-214-a.md',marker(4),marker(5)),'214A(4) complete parent mismatch')
    a1=one(parent,r'^[ \t]*\(a\)[ \t]+','214A(4)(a)');b1=one(parent,r'^[ \t]*\(b\)[ \t]+','214A(4)(b)')
    need(a1.start()<b1.start(),'paragraph (a)/(b) order mismatch')
    target2=flat(parent[b1.start():]);cb=bounded(c['s-214-a.md'],marker(4),marker(5),'corpus 214A(4)')
    cb1=one(cb,r'^[ \t]*\(b\)[ \t]+','corpus 214A(4)(b)')
    need(target2==flat(cb[cb1.start():]) and target2.startswith('(b) the Commission may direct an applicant '),'214A(4)(b) distinct Commission power role mismatch')
    nextroot=root(ps[314],'215',r'False or misleading statements, etc\.')
    source=flat(bounded(ps[314],marker(6),r'^[ \t]*False or misleading statements, etc\.[ \t]*$','214A(6)'))
    need(nextroot.start()>one(ps[314],marker(6),'source clause').start(),'next section precedes source')
    ref=r'subsection 214\(3\) or paragraph 214 A\(4\)\(b\)'
    need(len(re.findall(ref,source))==1 and source.count('214 A(4)(b)')==1,'wrong typed source reference or printed extraction split')
    # This single observed extraction split is verified before normalizing.
    # No generic letter/number-spacing repair.
    src_normal=source.replace('214 A(4)(b)','214A(4)(b)',1)
    need(src_normal==corpus_clause(c,'s-214-a.md',marker(6),None) and source.startswith('(6) Any person '),'214A(6) complete source mismatch')
    # Separate wording controls in their own principal roots, not the adjacent clauses.
    root(ps[390],'256P','Duties and responsibilities of a trustee-manager')
    q=root(ps[391],'256Q','Duties and responsibilities of officers and agents')
    p3=one(ps[391],marker(3),'256P(3)');p4=one(ps[391],marker(4),'256P(4)')
    need(p3.start()<p4.start()<q.start(),'256P/256Q ownership mismatch')
    one(ps[392],marker(4),'256Q(4) start on preceding physical page')
    q5=one(ps[393],marker(5),'256Q(5)');q6=one(ps[393],marker(6),'256Q(6)')
    r=root(ps[393],'256R','Acquisition of interest in a business trust')
    need(q5.start()<q6.start()<r.start(),'256Q/256R ownership mismatch')
    wording1=flat(bounded(ps[391],marker(3),marker(4),'256P(3)'))
    wording2=flat(bounded(ps[393],marker(5),marker(6),'256Q(5)'))
    need(wording1==corpus_clause(c,'s-256-p.md',marker(3),marker(4)) and wording1.count('commits of an offence')==1,'256P(3) dated wording mismatch')
    need(wording2==corpus_clause(c,'s-256-q.md',marker(5),marker(6)) and wording2.count('commits of an offence')==1,'256Q(5) dated wording mismatch')
    return {'mixed_source':{'address':[671,'214A',6],'physical_page':314,'root_physical_page':312,'blob':PINS['s-214-a.md'],'bounded_clause_sha256':sha(source),'corpus_comparison':'one exact observed layout split in 214 A(4)(b), then whitespace-only','connector':'or','targets':[
       {'address':[671,'214',3],'depth':'subsection','physical_page':311,'role':'direct prohibition wording','blob':PINS['s-214.md'],'bounded_clause_sha256':sha(target1)},
       {'address':[671,'214A',4,'b'],'depth':'paragraph','physical_page':313,'role':'Commission power to direct applicant wording, not instantiated applicant duty','blob':PINS['s-214-a.md'],'bounded_clause_sha256':sha(target2)}]},
       'trustee_wording':[{'address':[671,'256P',3],'root_physical_page':390,'physical_page':391,'blob':PINS['s-256-p.md'],'bounded_clause_sha256':sha(wording1),'extra_of_present':True},
                         {'address':[671,'256Q',5],'root_physical_page':391,'physical_page':393,'blob':PINS['s-256-q.md'],'bounded_clause_sha256':sha(wording2),'extra_of_present':True}]}

def controls(ps,c):
    mutations=[(311,'214. (1)','214A. (1)'),(312,'214A. (1)','214. (1)'),(311,'(3) No person can','(3) The Commission may'),(313,'the Commission may direct an applicant','the applicant shall'),(313,'(b) the Commission may direct','(c) the Commission may direct'),(313,'(4)   In respect','(5)   In respect'),(314,'subsection 214(3) or','subsection 214(3) and'),(314,'214 A(4)(b)','214A(4)(b)'),(314,'214 A(4)(b)','214 A(4)(a)'),(314,'paragraph 214 A','subsection 214 A'),(314,'215. (1)','214A. (1)'),(390,'256P. (1)','256Q. (1)'),(391,'256Q. (1)','256P. (1)'),(391,'commits of an','commits an'),(393,'commits of an','commits an'),(393,'256R. (1)','256Q. (1)')]
    count=0
    def reject(pages,corpus):
        nonlocal count
        try:check(pages,corpus)
        except ValueError:count+=1;return
        raise ValueError('negative control accepted')
    for n,a,b in mutations:
        need(ps[n].count(a)==1,'control mutation not unique');alt=dict(ps);alt[n]=alt[n].replace(a,b);reject(alt,c)
    for a,b in [(311,313),(391,393),(312,314)]:
        alt=dict(ps);alt[a],alt[b]=alt[b],alt[a];reject(alt,c)
    alt=dict(c);alt['s-214.md'],alt['s-214-a.md']=alt['s-214-a.md'],alt['s-214.md'];reject(ps,alt)
    alt=dict(c);alt['s-256-p.md'],alt['s-256-q.md']=alt['s-256-q.md'],alt['s-256-p.md'];reject(ps,alt)
    return count

def replay(pdf,corpus):
    ps=pages(pdf);c=pin_corpus(corpus);result=check(ps,c);tested=controls(ps,c)
    return {'scope':'Dated exact printed-source roles only; no legal effect, amendment authority, commencement or classification','source_pdf_sha256':PDF_SHA,'source_bytes':3387784,'physical_pages':607,'dated_edition':'2024-02-05','not_authentic_text_cover':True,'corpus_revision':REV,'source_roles':result,'semantic_negative_controls_rejected':tested,'prior_2012_2021_2026_editions_not_replayed_here':True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pdf',required=True,type=Path);p.add_argument('--corpus',required=True,type=Path);a=p.parse_args()
    try:result=replay(a.pdf.read_bytes(),a.corpus)
    except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError) as exc:
        print(f'Act 671 2024 source-role replay refused: {exc}',file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0

if __name__=='__main__':sys.exit(main())
