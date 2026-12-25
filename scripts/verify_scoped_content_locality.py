#!/usr/bin/env python3
"""Fixed-pattern projection locality certificate for v0.36, not a Lean theorem."""
from collections import Counter
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
ENGINE_BLOB='b05e928682060bf359af156d4142064de88439a7'
OLD=('an','operator');NEW=('a','takaful','operator');PATTERNS=(OLD,NEW)
OTHER='__other__';ALPHABET=('an','operator','a','takaful',OTHER);RADIUS=max(map(len,PATTERNS))-1

def need(ok,msg):
    if not ok:raise ValueError(msg)

def engine():
    path=ROOT/'scoped_content_v36.py';raw=path.read_bytes()
    need(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==ENGINE_BLOB,'existing scoped engine blob mismatch')
    spec=importlib.util.spec_from_file_location('pinned_scoped_engine',path)
    need(spec is not None and spec.loader is not None,'missing pinned engine loader');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    need(mod.OLD==OLD and mod.NEW==NEW,'fixed phrase pin mismatch');return mod

def starts(seq,pattern):
    need(bool(pattern),'empty pattern')
    return tuple(i for i in range(len(seq)-len(pattern)+1) if all(seq[i+j]==t for j,t in enumerate(pattern)))

def touching(left,block,right,pattern):
    need(bool(block),'empty edited block');lo=len(left);hi=lo+len(block);m=len(pattern)
    return sum(i<hi and i+m>lo for i in starts(left+block+right,pattern))

def decompose(left,block,right,pattern):
    m=len(pattern);lo=len(left);hi=lo+len(block);positions=starts(left+block+right,pattern)
    a=tuple(i for i in positions if i+m<=lo);b=tuple(i for i in positions if i>=hi);c=tuple(i for i in positions if i<hi and i+m>lo)
    need(len(a)+len(b)+len(c)==len(positions) and len(set(a+b+c))==len(positions),'partition disagreement')
    need(len(a)==len(starts(left,pattern)) and len(b)==len(starts(right,pattern)) and len(c)==touching(left,block,right,pattern),'component disagreement');return len(c)

def cropped(left,block,right,pattern,radius):
    need(radius>=0,'negative radius');return touching(left[-radius:] if radius else (),block,right[:radius],pattern)

def local_count(left,block,right,pattern,radius):
    need(radius>=len(pattern)-1,'wrong context radius');exact=decompose(left,block,right,pattern)
    need(cropped(left,block,right,pattern,radius)==exact,'touching count changed after trim');return exact

def classify(seq):return tuple(x if x in ALPHABET[:-1] else OTHER for x in seq)

def require_delta(left,before,after,right):
    d=tuple(local_count(left,after,right,p,RADIUS)-local_count(left,before,right,p,RADIUS) for p in PATTERNS)
    need(d==(-1,1),'wrong fixed projection delta');return d

def count(seq):return tuple(len(starts(seq,p)) for p in PATTERNS)

def actual(mod,left,right):
    scope=mod.SCOPE;original=left+OLD+right;siblings={mod.OUTSIDE:OLD+NEW,('53','110D','1'):NEW+OLD,('169','110C','1'):('x',)+OLD}
    state={scope:original,**siblings};snapshot=dict(state);status='applied' if len(starts(original,OLD))==1 else 'ambiguous_anchor'
    expected={**state,scope:left+NEW+right} if status=='applied' else state
    s,result=mod.substitute(state,scope);need((s,result)==(status,expected)==mod.oracle(state,scope),'engine/oracle/full token disagreement')
    need(state==snapshot and all(result[k]==v for k,v in siblings.items()),'scope frame or input mutated')
    before={k:count(v) for k,v in state.items()};after={k:count(v) for k,v in result.items()}
    need((s,after)==mod.project(before,scope) and mod.counts(state)==before and mod.counts(result)==after,'count projection disagreement')
    if s=='applied':need(mod.substitute(result,scope)==('missing_anchor',result),'repeat did not refuse')
    return s

def controls(mod):
    n=0
    def reject(fn,*args):
        nonlocal n
        try:fn(*args)
        except ValueError:n+=1;return
        raise ValueError('negative control accepted')
    triple=('a',)*3;l=('a',)*2;b=('a',);r=l
    need(starts(('a',)*5,triple)==(0,1,2) and touching(l,b,r,triple)==3,'overlap witness missing')
    need(cropped(l,b,r,triple,1)==1 and cropped(l,b,r,triple,0)==0,'wrong-radius witness missing')
    for radius in (0,1):reject(local_count,l,b,r,triple,radius)
    need(local_count(l,b,r,triple,2)==3,'correct radius control failed')
    pair=('a','a');need(starts(('a',)*3,pair)==(0,1) and touching(b,b,b,pair)==2,'overlapping starts lost');n+=1
    for mutant in (NEW[:-1],NEW+OLD,NEW+NEW,('a','takaful','or','operator'),OLD):reject(require_delta,(),OLD,mutant,())
    # Generic substitution is NOT covered: an overlapping old pattern can increase its count.
    need(touching(b,triple,b,pair)-touching(b,pair,b,pair)==1,'generic overlap witness missing');n+=1
    # The count abstraction cannot detect added unrelated tokens; full equality can.
    extra=NEW+('unrelated',);need(require_delta((),OLD,extra,())==(-1,1) and extra!=NEW,'count-only blind spot missing');n+=1
    state={mod.SCOPE:OLD,mod.OUTSIDE:OLD};status,expected=mod.substitute(state,mod.SCOPE)
    wrong={mod.SCOPE:extra,mod.OUTSIDE:OLD};need(status=='applied' and mod.counts(wrong)==mod.counts(expected) and wrong!=expected,'full-token mutant not distinguished');n+=1
    for connector in ('and','or'):
        st={mod.SCOPE:('an',connector,'operator'),mod.OUTSIDE:OLD};need(mod.substitute(st,mod.SCOPE)==('missing_anchor',st)==mod.oracle(st,mod.SCOPE),'noncontiguous anchor mutation matched');n+=1
    for scope in (('169','110C','2'),('53','110D','1'),('53','110C','3'),('53','110C')):
        need(mod.substitute(state,scope)==('missing_scope',state),'wrong scope not refused');n+=1
    mutant={mod.SCOPE:NEW,mod.OUTSIDE:NEW};need(mutant!=expected and mod.counts(mutant)!=mod.counts(expected),'global sibling mutant undetected');n+=1
    return n

def replay(mod):
    contexts=[t for n in range(RADIUS+1) for t in product(ALPHABET,repeat=n)];need(len(contexts)==len(set(contexts))==31,'context roster drift')
    signatures=Counter();local=Counter();long=Counter();crosschecks=0;rows=[]
    for left,right in product(contexts,repeat=2):
        d=require_delta(left,OLD,NEW,right);signature=tuple(touching(left,b,right,p) for b in PATTERNS for p in PATTERNS)
        signatures[signature]+=1;rows.append((left,right,signature,d));local[actual(mod,left,right)]+=1
        l2=tuple('other-L' if x==OTHER else x for x in left);r2=tuple('other-R' if x==OTHER else x for x in right)
        need(classify(l2)==left and classify(r2)==right,'token equivalence drift')
        cases=((('remote-left',)*12+NEW+('separator-L',)+l2,r2+('separator-R',)+NEW+('remote-right',)*12),
               (OLD+('remote-left',)*13+l2,r2+('remote-right',)*15),
               (('remote-left',)*15+l2,r2+('remote-right',)*13+OLD))
        for l,r in cases:
            for b in PATTERNS:
                for pat in PATTERNS:
                    need(local_count(l,b,r,pat,RADIUS)==touching(left,b,right,pat),'long-context touch disagreement');crosschecks+=1
            need(require_delta(l,OLD,NEW,r)==d,'distant content changed local delta');long[actual(mod,l,r)]+=1
    need(len(rows)==961 and signatures=={(1,0,0,1):961} and sum(local.values())==961 and sum(long.values())==2883,'certificate roster drift')
    tested=controls(mod);fp=hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()
    return {'scope':'Fixed exact phrase-count locality certificate; mathematical lift relies on nonempty contiguous patterns and stated partition; no Lean kernel or legal claim','pinned_engine_git_blob':ENGINE_BLOB,'alphabet_size':len(ALPHABET),'radius':RADIUS,'context_classes_each_side':len(contexts),'exhaustive_boundary_context_pairs':len(rows),'touching_count_signatures':[{'before_old_before_new_after_old_after_new':list(k),'cases':v} for k,v in sorted(signatures.items())],'fixed_delta_old_new':[-1,1],'local_engine_cases':dict(local),'long_synthetic_engine_cases':dict(long),'long_touching_count_crosschecks':crosschecks,'adversarial_controls':tested,'certificate_fingerprint_sha256':fp,'count_only_blind_spot_detected_by_full_token_oracle':True,'legal_replay_eligible':False}

def main():
    try:result=replay(engine())
    except (ValueError,OSError,TypeError,ImportError) as exc:
        print(f'Scoped locality certificate refused: {exc}',file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0

if __name__=='__main__':sys.exit(main())
