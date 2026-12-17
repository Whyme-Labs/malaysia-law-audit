#!/usr/bin/env python3
"""v0.37: narrow source-backed nested amendment cues + immutable slot replay.
Development model, not a legal consolidation engine. No source text exported.
"""
from __future__ import annotations
import itertools
import re
import unittest
from dataclasses import dataclass, replace
from reference_spans import PIN, canonical, sha256, require
from reference_context_v30 import first_body

SID = r"\d+[a-z]*"
LABEL = r"\(([a-z0-9]+)\)"
ROOT = re.compile(r"^\d+\.\s+(Section|Subsection)\s+("+SID+r")(?:\((\d+[a-z]*)\))?\s+of the principal Act is amended\s*(.*)$", re.I)
HEADING = re.compile(r"^Amendment of section ("+SID+r")$", re.I)
CUE = re.compile(r"\b(?:inserting after|deleting|substituting for|renumbering)\s+(?:subsections?|paragraphs?)\s+\(",re.I)
BRANCH = re.compile(r"^\(([a-z])\)\s+(.+)$",re.I)
INSERT = re.compile(r"^by inserting after (subsection|paragraph) "+LABEL+r" the following (subsections?|paragraphs?)\s*:\s*$",re.I)
REPLACE = re.compile(r"^by substituting for (subsection|paragraph) "+LABEL+r" the following (subsection|paragraph)\s*:\s*$",re.I)
DELETE = re.compile(r"^by deleting (subsection|paragraph) "+LABEL+r"\s*[.;,]?(?:\s+and)?\s*$",re.I)
RENUMBER = re.compile(r"^by renumbering (subsection|paragraph) "+LABEL+r" as (subsection|paragraph) "+LABEL+r"\s*[.;,]?(?:\s+and)?\s*$",re.I)
ROW = re.compile(r"^\s*[\u201c]?\s*\(([a-z0-9]+)\)\s+",re.I)
ROMAN = re.compile(r"^\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\)\s+",re.I)


def kind_ok(kind, token):
    pat = r"\d+[a-z]*" if kind == "subsection" else r"[a-z]+"
    return re.fullmatch(pat, token, re.I) is not None


def quoted_block(lines, index):
    """Only a balanced, standalone smart-quoted block is recognized."""
    i=index
    while i<len(lines) and not lines[i].strip(): i+=1
    if i==len(lines) or not lines[i].lstrip().startswith("\u201c"): return None
    start=i
    depth=0
    for j in range(i,len(lines)):
        for ch in lines[j]:
            if ch=="\u201c": depth+=1
            elif ch=="\u201d": depth-=1
            if depth<0: return None
        if depth==0:
            if not re.search(r"\u201d[.;]?(?:\s+and)?\s*$",lines[j]): return None
            return start,j+1
    return None


def block_labels(lines, block, kind, plural):
    start,end=block
    found=[]
    for row in lines[start:end]:
        m=ROW.match(row)
        if m and kind_ok(kind,m[1]): found.append(m[1].upper())
    first=ROW.match(lines[start])
    if not first or not found or found[0]!=first[1].upper(): return None
    if len(set(found))!=len(found): return None
    if plural:
        # Multi-paragraph text may contain ambiguous roman child labels.
        if kind!="subsection" or len(found)<2: return None
    elif len(found)!=1: return None
    return found


def nested_ops(heading, lines):
    """Recognize only direct instructions under a concordant section/subsection preamble.
    Return (accepted, deferred). Unclosed/ambiguous quote or branch boundary stops scanning.
    The extracted path is a lexical candidate, never a legal instruction.
    """
    h=HEADING.fullmatch(heading)
    n,first=first_body(lines)
    m=ROOT.fullmatch(first) if h else None
    if not m or m[2].upper()!=h[1].upper():
        return [],[{"line":i+1,"reason":"unsupported_root_or_heading"} for i,s in enumerate(lines) if CUE.search(s)]
    kind=m[1].lower()
    if (kind=="subsection") != bool(m[3]):
        return [],[{"line":n,"reason":"root_depth_mismatch"}]
    section=m[2].upper()
    parent=[m[3].upper()] if m[3] else []
    child="paragraph" if parent else "subsection"
    accepted=[]; deferred=[]

    def process(text, i, next_i):
        # Return next physical line index; None stops on unresolved content boundary.
        a=INSERT.fullmatch(text); b=REPLACE.fullmatch(text)
        d=DELETE.fullmatch(text); r=RENUMBER.fullmatch(text)
        if not any((a,b,d,r)):
            if CUE.search(text): deferred.append({"line":i+1,"reason":"unsupported_instruction_shape"})
            return next_i
        match=a or b or d or r
        anchor=match[2].upper()
        if match[1].lower()!=child or not kind_ok(child,anchor):
            deferred.append({"line":i+1,"reason":"child_kind_or_label_mismatch"}); return next_i
        op={"section":section,"parent":parent,"child_kind":child,"line":i+1}
        if a or b:
            plural=a is not None and a[3].lower().endswith("s")
            expected=child+"s" if plural else child
            if match[3].lower()!=expected:
                deferred.append({"line":i+1,"reason":"declared_block_kind_mismatch"}); return next_i
            block=quoted_block(lines,next_i)
            if not block:
                deferred.append({"line":i+1,"reason":"unconfirmed_quote_boundary"}); return None
            labels=block_labels(lines,block,child,plural)
            if not labels or (b and labels!=[anchor]) or (a and anchor in labels):
                deferred.append({"line":i+1,"reason":"ambiguous_block_labels"})
                return block[1]
            op.update(operation="insert" if a else "replace",targets=labels,
                      after=anchor if a else None,quote_lines=[block[0]+1,block[1]])
            accepted.append(op); return block[1]
        if d: op.update(operation="delete",targets=[anchor],after=None)
        else:
            target=r[4].upper()
            if r[3].lower()!=child or not kind_ok(child,target) or target==anchor:
                deferred.append({"line":i+1,"reason":"invalid_renumber_target"}); return next_i
            op.update(operation="renumber",targets=[anchor],new_label=target,after=None)
        accepted.append(op); return next_i

    suffix=m[4].strip()
    if suffix.lower().startswith("by "):
        end=process(suffix,n-1,n)
        if end is None: end=n
        # Any extra structural cues beyond a single root instruction are not inferred.
        for j in range(end,len(lines)):
            if CUE.search(lines[j]): deferred.append({"line":j+1,"reason":"unconfirmed_trailing_instruction"})
        return accepted,deferred
    if suffix not in {"\u2014","\u2013","-",":"}:
        return [],[{"line":i+1,"reason":"unsupported_preamble"} for i,s in enumerate(lines) if CUE.search(s)]
    i=n; expected=0; nested=False
    while i<len(lines):
        text=lines[i].strip()
        if not text: i+=1; continue
        if text.startswith("\u201c"):
            block=quoted_block(lines,i)
            if not block:
                deferred.append({"line":i+1,"reason":"unconfirmed_quote_boundary"}); break
            i=block[1]; continue
        branch=BRANCH.fullmatch(text)
        letter=chr(ord("a")+expected) if expected<26 else None
        if branch and branch[1].lower()==letter:
            # Roman i/v/x can be nested under an open clause, so fail closed.
            if nested and ROMAN.match(text):
                deferred.append({"line":i+1,"reason":"ambiguous_branch_level"}); break
            expected+=1
            body=branch[2].strip()
            nested=body.endswith(("\u2014","\u2013",":","-")) and not body.lower().startswith("by ")
            end=process(body,i,i+1)
            if end is None: break
            i=end; continue
        if ROMAN.match(text):
            if CUE.search(text): deferred.append({"line":i+1,"reason":"nested_branch_not_resolved"})
            i+=1; continue
        if branch:
            deferred.append({"line":i+1,"reason":"branch_sequence_unconfirmed"}); break
        if CUE.search(text):
            deferred.append({"line":i+1,"reason":"unconfirmed_instruction_level"})
        i+=1
    # Expose all unparsed cue lines even when an uncertain boundary stopped parsing.
    covered={x["line"] for x in accepted+deferred}
    for j,s in enumerate(lines,1):
        if CUE.search(s) and j not in covered:
            deferred.append({"line":j,"reason":"other_or_embedded_cue_not_resolved"})
    return accepted,deferred


@dataclass(frozen=True)
class Slot:
    identity: str
    label: str
    active: bool
    history: tuple

@dataclass(frozen=True)
class State:
    scope: tuple
    slots: tuple
    events: tuple=()


def initial(scope, rows):
    return State(scope,tuple(Slot("initial:"+k,k,a,(("initial",k,a),)) for k,a in rows))


def valid(state):
    return (len({s.identity for s in state.slots})==len(state.slots)
            and len({s.label for s in state.slots})==len(state.slots)
            and len(set(state.events))==len(state.events)
            and all(s.history and s.history[-1][1:]==(s.label,s.active) for s in state.slots))


def apply(state, op):
    require(valid(state),"invalid state")
    event=op["event"]; mode=op["operation"]; targets=op["targets"]
    def reject(reason): return reason,state
    if op["scope"]!=state.scope: return reject("wrong_scope")
    if event in state.events: return reject("duplicate_event")
    if not targets or len(set(targets))!=len(targets): return reject("invalid_targets")
    slots=list(state.slots); index={s.label:i for i,s in enumerate(slots)}
    if mode=="insert":
        if any(t in index for t in targets): return reject("target_collision")
        if op["after"] not in index: return reject("missing_anchor")
        p=index[op["after"]]+1
        slots[p:p]=[Slot(event+":"+t,t,True,((event,t,True),)) for t in targets]
    elif mode in {"delete","replace","renumber"} and len(targets)==1:
        t=targets[0]
        if t not in index: return reject("missing_target")
        i=index[t]; s=slots[i]
        if not s.active: return reject("inactive_target")
        k=op.get("new_label") if mode=="renumber" else t
        if mode=="renumber" and (not k or k in index): return reject("target_collision")
        a=mode!="delete"
        slots[i]=replace(s,label=k,active=a,history=s.history+((event,k,a),))
    else: return reject("unsupported_operation")
    out=State(state.scope,tuple(slots),state.events+(event,))
    require(valid(out),"invalid resulting state")
    return "applied",out


def oracle(state,op):
    """Independent keyed journal and ordered key list, no calls to apply."""
    e=op["event"]; ts=op["targets"]; mode=op["operation"]
    if op["scope"]!=state.scope: return "wrong_scope",state
    if e in state.events: return "duplicate_event",state
    if not ts or len(set(ts))!=len(ts): return "invalid_targets",state
    order=[s.identity for s in state.slots]
    records={s.identity:[s.label,s.active,list(s.history)] for s in state.slots}
    labels={r[0]:k for k,r in records.items()}
    if mode=="insert":
        if set(ts)&set(labels): return "target_collision",state
        if op["after"] not in labels: return "missing_anchor",state
        anchor=labels[op["after"]]; keys=[]
        for t in ts:
            k=e+":"+t; keys.append(k); records[k]=[t,True,[(e,t,True)]]
        order=[item for k in order for item in ([k]+keys if k==anchor else [k])]
    elif mode in {"delete","replace","renumber"} and len(ts)==1:
        t=ts[0]
        if t not in labels: return "missing_target",state
        r=records[labels[t]]
        if not r[1]: return "inactive_target",state
        k=op.get("new_label") if mode=="renumber" else t
        if mode=="renumber" and (not k or k in labels): return "target_collision",state
        r[0]=k; r[1]=mode!="delete"; r[2].append((e,r[0],r[1]))
    else: return "unsupported_operation",state
    return "applied",State(state.scope,tuple(Slot(k,records[k][0],records[k][1],tuple(records[k][2])) for k in order),state.events+(e,))


def synthetic_exhaustive():
    scope=("53","27")
    labels=("1","2","3")
    ops=[]
    for t in labels:
        for a in labels:
            if t!=a:
                ops.append(dict(scope=scope,event="E",operation="insert",targets=[t],after=a))
                ops.append(dict(scope=scope,event="E",operation="renumber",targets=[t],new_label=a))
        for mode in ("delete","replace"):
            ops.append(dict(scope=scope,event="E",operation=mode,targets=[t]))
    for a in labels:
        ts=[t for t in labels if t!=a]
        ops.append(dict(scope=scope,event="E",operation="insert",targets=ts,after=a))
    tally={"states":0,"trials":0,"applied":0,"rejected":0,"oracle_disagreements":0}
    for n in range(4):
        for keys in itertools.permutations(labels,n):
            for flags in itertools.product((False,True),repeat=n):
                state=initial(scope,zip(keys,flags)); tally["states"]+=1
                for op in ops:
                    status,out=apply(state,op)
                    require((status,out)==oracle(state,op),"independent oracle disagreement")
                    require(valid(out),"invalid result")
                    tally["trials"]+=1
                    if status=="applied":
                        tally["applied"]+=1
                        require(apply(out,op)==("duplicate_event",out),"event replay guard")
                    else:
                        tally["rejected"]+=1
                        require(out==state,"partial commit")
    require(tally["states"]==79 and tally["trials"]==79*len(ops),"enumeration drift")
    return tally


class Tests(unittest.TestCase):
    def test_exhaustive(self):
        t=synthetic_exhaustive()
        self.assertGreater(t["applied"],0);self.assertGreater(t["rejected"],0)
    def test_rename_identity(self):
        s=initial(("53","27"),[("1",True),("2",True)])
        op=dict(scope=s.scope,event="r",operation="renumber",targets=["1"],new_label="3")
        status,t=apply(s,op)
        self.assertEqual(status,"applied")
        self.assertEqual(t.slots[0].identity,s.slots[0].identity)
        self.assertEqual(t.slots[0].history,(("initial","1",True),("r","3",True)))
        self.assertEqual(t.slots[1],s.slots[1])
        self.assertEqual(apply(s,{**op,"scope":("378","27")}),("wrong_scope",s))
    def test_insert_atomic(self):
        s=initial(("53","27"),[("1",True),("3",False)])
        op=dict(scope=s.scope,event="i",operation="insert",targets=["2","3"],after="1")
        self.assertEqual(apply(s,op),("target_collision",s))
    def test_parser(self):
        lines=["# Section 9. Amendment of section 27","","9. Section 27 of the principal Act is amended\u2014",
               "", "(a) by inserting after subsection (1) the following subsections:","",
               "\u201c(1a) synthetic","", "(1b) synthetic.","", "(a) subordinate item.\u201d; and","",
               "(b) by deleting subsection (2)."]
        ops,defers=nested_ops("Amendment of section 27",lines)
        self.assertEqual([(o["operation"],o["targets"]) for o in ops],[("insert",["1A","1B"]),("delete",["2"])])
        self.assertFalse(defers)
        lines[10]="(a) subordinate item."
        ops,defers=nested_ops("Amendment of section 27",lines)
        self.assertFalse(ops);self.assertTrue(defers)
    def test_renumber_parse(self):
        lines=["# Section 3. Amendment of section 27","","3. Section 27 of the principal Act is amended by renumbering subsection (2) as subsection (3)."]
        ops,defers=nested_ops("Amendment of section 27",lines)
        self.assertEqual((ops[0]["operation"],ops[0]["targets"],ops[0]["new_label"]),("renumber",["2"],"3"))
        self.assertFalse(defers)
        lines[2]=lines[2].replace("as subsection","as paragraph")
        ops,defers=nested_ops("Amendment of section 27",lines)
        self.assertFalse(ops);self.assertTrue(defers)

if __name__=="__main__":
    unittest.main(verbosity=2)
