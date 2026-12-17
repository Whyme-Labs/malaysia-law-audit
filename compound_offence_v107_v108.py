#!/usr/bin/env python3
"""v107–108: exact local multi-target and multi-actor offence observations.

The frozen lexical denominator is unchanged. A clause may have more than one
cue, actor group, target or sanction tier. None of these observations proves
legal applicability, actor liability, currentness or the absence of exceptions.
"""
from __future__ import annotations
import argparse,json,re,unittest
from collections import Counter,defaultdict
from pathlib import Path
from reference_spans import ROOT,PIN,git,require,sha256
from reference_context_v30 import Sources
from independent_replay_v70_v71 import exact_id
from gap_penalty_replay_v84_v85 import restored,normal_address,fine_value
from direct_offence_coverage_v86 import make_anchor,VERB
from embedded_address_actors_v92_v93 import parse_variant
from conditional_penalty_v103_v104 import prior_bound

HEADER=re.compile(r"^#\s+Section\s+(\d+[A-Za-z]*)(?:[.\s]|$)",re.I)
ROOT_LINE=re.compile(r"^\s*(?P<stars>\*{0,2})(?P<number>\d+[A-Za-z]*)\.\s+(?P<body>\S.*)$")
ROOT_MARK=re.compile(r"^\s*\*{0,2}\d+[A-Za-z]*\.\s+\S")
PARENT=re.compile(r"\((?P<label>[1-9]\d*[A-Za-z]*)\)\s+")
AMBIGUOUS=re.compile(r"^\s*(?:\[|#|PART\s+[IVXLCDM]+[A-Z]?\s*$|(?:(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH)\s+)?SCHEDULE\s*$)|\b(?:is|are)\s+(?:hereby\s+)?(?:amended|modified)\s+by\b",re.I)
LABEL=r"\([1-9]\d*[A-Za-z]*\)"
LIST=LABEL+r"(?:(?:,\s*"+LABEL+r")*(?:,?\s+or\s+"+LABEL+r"))?"
ACTORS=(
 "Any person","A person","Every person","Any director","A director","Any officer of the company","An officer of the company",
 "Any officer","An officer","Any authorized person","An authorized person","Any prescribed institution","A prescribed institution",
 "Any reporting institution","A reporting institution","Any associate of a business","A data controller","A data processor",
 "Any data controller","Any data processor","Any water distribution licensee","A water distribution licensee",
 "Any national critical information infrastructure entity","Any national critical information infrastructure sector lead",
 "A national critical information infrastructure entity","A national critical information infrastructure sector lead",
 "A private employment agency","Any private employment agency","A licensee","Any licensee","A licensed person","Any licensed person",
 "Any registered person","A registered person","Any registered proprietor","A registered proprietor","A taxable person","Any taxable person",
 "A foreign registered person","Any foreign registered person","An employer","Any employer","A company","Any company",
 "Any credit facility provider","A credit facility provider","Any licensed bank","A licensed bank","Any licensed insurer","A licensed insurer",
 "Any institution","An institution","Any approved person","An approved person","Any participant","A participant",
 "Any operator","An operator","Any auditor","An auditor","Any receiver","A receiver","Any agent","An agent",
 "Any body corporate","A body corporate","Any financial institution","A financial institution","Any occupier","An occupier",
 "Any manager","A manager","Any proprietor","A proprietor","Any master","A master","Any owner","An owner",
 "Any person responsible for the Bank","A person responsible for the Bank"
)
SUBJECT=r"(?:"+ "|".join(re.escape(s) for s in sorted(ACTORS,key=len,reverse=True))+r")\s+(?:who|which|that)"
REPORT=r"any reporting institution which, or the director, officer or employee of the reporting institution who,"
GROUP=re.compile(r"(?P<subject>"+REPORT+"|"+SUBJECT+r")\s+(?P<verb>"+VERB+r")\s+subsection\s+(?P<targets>"+LIST+r")",re.I)
SPECIAL=re.compile(r"(?P<condition>Where the Bank|If a limited liability partnership)\s+(?P<verb>fails to comply with)\s+subsection\s+(?P<targets>"+LIST+r")",re.I)
JOIN=re.compile(r"\s+(?P<connector>or|and)\s+",re.I)
QUALIFIER=re.compile(r"Subject to (?:subsection "+LABEL+r"|sections? [1-9]\d*[A-Za-z]*(?: and [1-9]\d*[A-Za-z]*)?),\s+",re.I)
DECL=re.compile(r",?\s+(?P<declaration>commits an offence|shall be guilty of an offence|is guilty of an offence)\s+and\s+shall\s*,?\s*(?:on conviction\s*,?\s*be liable|be liable\s*,?\s*on conviction\s*,?)",re.I)
BANK_DECL=re.compile(r",\s+(?P<declaration>it shall be guilty of an offence)\s+and\s+shall\s*,?\s*on conviction\s*,?\s*be liable",re.I)
LLP_DECL=re.compile(r",\s+(?P<declaration>the limited liability partnership and every partner of the limited liability partnership commit an offence)\s+and\s+shall\s*,?\s*on conviction\s*,?\s*be liable",re.I)
DIRECT_TAIL=re.compile(r"\s+to\s+(?P<sanction>.+)\.",re.I)
BRANCH_TAIL=re.compile(r"(?:\s+to)?[—–-]",re.I)
EXPLICIT_REPEAT=re.compile(r"(?:,\s+and\s+|\s+and,\s+)(?P<condition>for a second or subsequent offence)(?:,?\s+(?:(?:he|it|the offender) shall be liable\s+)?)\s*to\s+",re.I)
DAILY=re.compile(
 r",?\s+and,?\s+in the case of a continuing offence,?\s+"
 r"(?:(?:shall,?\s+in addition,?\s+be liable to a daily fine)|(?:to a further fine))\s+not exceeding\s+(?P<cap>[a-z0-9 -]+?)\s+ringgit\s+for\s+(?P<unit>each day|every day(?: or part of a day)?)\s+(?:(?:during which the offence continues(?:(?P<after> after conviction)| to be committed)?)|(?:the offence continues to be committed))$",re.I)
ACT_BRANCH=re.compile(r"\((?P<label>[ab])\)\s+(?P<condition>if such person is (?P<negative>not )?a (?P<actor>body corporate(?:, partnership or society)?)),\s+to\s+(?P<sanction>.+?)(?P<ending>; or|;|\.)",re.I)
TOKEN=re.compile(LABEL)
# Controls are full physical offence lines pinned to the extraction. Expected
# target groups, fine ceilings, custody months, daily cap, and cue cardinality.
C={
 ("acts/1967/235-customs/s-100-a.md",35):("d14a2db550a8840ed4e2b47c7761cbfb1dd6518e",[["1","2","3","4","5"]],[(100000,60)],None),
 ("acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/s-013.md",29):("96f329b7c204d1fb11e56cc387f9c776ac5daed6",[["1","3B"]],[(1000000,None)],None),
 ("acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict/s-014.md",21):("f17089c472d201e0cc35b2fc485631d5bddf5617",[["1"],["4"]],[(1000000,None)],None),
 ("acts/2002/618-development-financial-institutions/s-018.md",7):("19b70510301f770462737fbde752e96cbd46d37b",[["1"],["2"]],[(25000000,96)],None),
 ("acts/2013/758-financial-services/s-014.md",13):("d17271f77cc568afb07fbc0b6cd8dccfc862b936",[["1","3"]],[(25000000,96)],None),
 ("acts/2013/759-islamic-financial-services/s-015.md",9):("278c6ac9fc4fc9198d380fe9c7d6eec6c5fcaf3c",[["1","3"]],[(25000000,96)],None),
 ("acts/2016/777-companies/s-123.md",15):("73eabea3518ee8024b00ef39e5e6b9390ac65e20",[["1","2"]],[(3000000,60)],None),
 ("acts/2010/709-personal-data-protection/sec-005.md",12):("f21428ec42e91847f1e2c687552c53f6bd21c8d1",[["1"],["1A"]],[(1000000,36)],None),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-010.md",5):("d9acec30c77526749b0d31b7f62b67cfb5a614c0",[["1"]],[(5000000,None)],None),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-012.md",19):("a70392342a4bf5a001e0fab1d6e088d2c8c1ffa2",[["1"]],[(1000000,None)],1000),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-019.md",39):("9c8fb3a3dab8dc01d4484c165e75b9bec8b6295a",[["1","2","3","5"]],[(1000000,None)],1000),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-019.md",41):("9c8fb3a3dab8dc01d4484c165e75b9bec8b6295a",[["4"]],[(1000000,None)],None),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-039.md",25):("2111fdcfe729dcc7cb01928541b4db6cce1e2e27",[["1","4"]],[(3000000,36)],3000),
 ("acts/1997/571-bank-simpanan-nasional-berhad/s-039.md",27):("2111fdcfe729dcc7cb01928541b4db6cce1e2e27",[["3","5"]],[(3000000,36)],None),
 ("acts/1971/28-kootu-funds-prohibition/s-004.md",15):("1455ecd7c796ce81f9d551e8407d165f524f3439",[["2","3"],["4"]],[(5000,36)],None),
 ("acts/2006/655-water-services-industry/s-041.md",9):("9d2f8545452625ea02a4df693821df93ae430493",[["1","2"]],[(300000,36)],None),
 ("acts/2018/807-service-tax/s-024.md",27):("3b0780261902f01fe40aa46751d9c422c80756d2",[["1","2","3","4","5A"]],[(50000,36)],None),
 ("acts/2024/854-cyber-security/s-020.md",13):("c99f1393853bdbf8b373776d89ace461d20790eb",[["1","2","3"]],[(100000,24)],None),
 ("acts/2024/854-cyber-security/s-020.md",15):("c99f1393853bdbf8b373776d89ace461d20790eb",[["5"]],[(100000,None)],None),
 ("acts/1981/246-private-employment-agencies/s-019.md",21):("6f9e037454ec0c5a274f57c1e357583357873b38",[["1","2","3"]],[(20000,None)],None),
 ("acts/2012/743-limited-liability-partnerships/s-069.md",13):("6d8480f2bc426c087a08cce379c54a989d6eeb5d",[["1"]],[(50000,6)],None),
 ("acts/2012/743-limited-liability-partnerships/s-069.md",15):("6d8480f2bc426c087a08cce379c54a989d6eeb5d",[["2","3"]],[(10000,None)],500),
 ("acts/1992/482-tourism-industry/s-011.md",9):("58230ab27e145dd0e1ba48b49373258fa5922f05",[["1","1A"]],[(500000,120)],5000),
 ("acts/2010/715-land-public-transport/s-036.md",9):("8a1f125bffbaf12df8277d600366bf12492e1cc6",[["1"]],[(10000,60)],500),
 ("acts/1993/500-direct-sales-and-anti-pyramid-scheme/s-004.md",5):("82d9d820337fd1c3c2e2be5b881d1f2e12d6b223",[["1"]],[(1000000,None),(2000000,None),(250000,60),(500000,120)],None),
 ("acts/1993/500-direct-sales-and-anti-pyramid-scheme/s-012.md",9):("f1ec0d03530ba686ef8822e4dcd3144aca9b92d9",[["3"]],[(200000,None),(100000,6)],None),
}
def finish(r):r["id"]=exact_id(r);return r
def anchor(ls,i,offset,span):return make_anchor(ls,i,offset+span[0],offset+span[1])
def key(a):return (a["line"],tuple(a["span"]["codepoints"]))
def label_key(v):
    m=re.fullmatch(r"([1-9]\d*)([A-Z]*)",v)
    return (int(m[1]),m[2]) if m else None

def scope_blocks(ls,section,root,marked):
    if root["root_state"]=="single_verified_root":pass
    elif root["root_state"]=="initial_root_unconfirmed" and marked and marked["disposition"]=="annotated_root_observed" and not marked["root_observation"]["later_root_like_markers"]:pass
    else:return None
    h=HEADER.match(ls[0]) if ls else None
    if not h or normal_address(h[1])!=section:return None
    first=next((i for i,l in enumerate(ls[1:],1) if l.strip()),None)
    if first is None:return None
    r=ROOT_LINE.fullmatch(ls[first])
    if not r or normal_address(r["number"])!=section or AMBIGUOUS.search(r["body"]):return None
    if bool(r["stars"])!=(root["root_state"]=="initial_root_unconfirmed"):return None
    p=PARENT.match(r["body"])
    if not p or p["label"]!="1":return None
    off=r.start("body")
    entries=[("1",first,off,p)]
    for i in range(first+1,len(ls)):
        l=ls[i]
        if ROOT_MARK.match(l) or AMBIGUOUS.search(l):return None
        m=PARENT.match(l)
        if m:entries.append((normal_address(m["label"]),i,0,m))
    labels=[r[0] for r in entries];ks=[label_key(k) for k in labels]
    if any(k is None for k in ks) or ks!=sorted(set(ks)):return None
    # Do not invent any intervening label. Require each integer root of the
    # sequence to be observed; allow ordered letter-suffix insertions.
    base=[n for n,s in ks if not s]
    if base!=list(range(1,base[-1]+1)) or any(n not in base for n,s in ks):return None
    result={}
    for j,(n,i,off,p) in enumerate(entries):
        stop=entries[j+1][1] if j+1<len(entries) else len(ls)
        result[n]={"line":i,"end":stop,"body_offset":off+p.end(),
            "parent_anchor":anchor(ls,i,off,p.span("label")),
            "continuation_lines":[k for k in range(i+1,stop) if ls[k].strip()]}
    return result

def parse_prefix(text):
    pos=0;qual=QUALIFIER.match(text)
    if qual:pos=qual.end()
    groups=[];joins=[]
    special=SPECIAL.match(text,pos)
    if special:
        g=special
        groups.append({"subject":g["condition"].lower(),"verb":g["verb"].lower(),"targets_range":g.span("targets"),"trigger_range":g.span(),"subject_range":g.span("condition")})
        pos=g.end()
        declaration=(BANK_DECL if g["condition"].lower()=="where the bank" else LLP_DECL).match(text,pos)
        kind="where_bank" if g["condition"].lower()=="where the bank" else "if_llp"
    else:
        while True:
            g=GROUP.match(text,pos)
            if g is None:return None
            groups.append({"subject":g["subject"].lower(),"verb":g["verb"].lower(),"targets_range":g.span("targets"),"trigger_range":g.span(),"subject_range":g.span("subject")})
            pos=g.end()
            c=JOIN.match(text,pos)
            if c and GROUP.match(text,c.end()):
                joins.append((c["connector"].lower(),c.span("connector")));pos=c.end()
                if len(groups)>=4:return None
                continue
            break
        declaration=DECL.match(text,pos);kind="literal_actor_reference_groups"
    if declaration is None:return None
    pos=declaration.end()
    for g in groups:
        a,b=g["targets_range"]
        hits=list(TOKEN.finditer(text[a:b]))
        g["targets"]=[normal_address(m[0][1:-1]) for m in hits]
        g["target_ranges"]=[(a+m.start(),a+m.end()) for m in hits]
        if not hits or len(g["targets"])!=len(set(g["targets"])) or len(hits)>20:return None
    return {"groups":groups,"join_ranges":joins,"qualifier_range":qual.span() if qual else None,
            "declaration_range":declaration.span("declaration"),"kind":kind,"tail_offset":pos}

def tiers(ls,i,off,text,branch=None):
    repeat=list(EXPLICIT_REPEAT.finditer(text))
    if len(repeat)>1:return None
    chunks=[("single",0,len(text),None)]
    if repeat:
        h=repeat[0];chunks=[("baseline_before_repeat",0,h.start(),None),("second_or_subsequent",h.end(),len(text),anchor(ls,i,off,h.span("condition")))]
    result=[]
    for t,a,b,cond in chunks:
        p=parse_variant(text[a:b])
        if p is None or p["fine_interval_status"]=="inverted_literal_bounds":return None
        result.append({"tier":t,"actor_branch":branch,"repeat_condition":cond,"literal_form":p["literal_form"],
            "fine_lower_ringgit":p["fine_lower_ringgit"],"fine_upper_ringgit":p["fine_upper_ringgit"],
            "imprisonment_max_months":p["imprisonment_max_months"],"source_anchor":anchor(ls,i,off,(a,b)),
            "amount_parts":{k:anchor(ls,i,off+a,v) for k,v in p["amount_ranges"].items()}})
    return result

def parse_clause(ls,block,section,labels):
    i=block["line"];off=block["body_offset"];text=ls[i][off:]
    p=parse_prefix(text)
    if p is None:return None,"unsupported_trigger_grammar"
    groups=p["groups"]
    if any(n not in labels for g in groups for n in g["targets"]):return None,"target_label_not_observed"
    tail=text[p["tail_offset"]:];m=DIRECT_TAIL.fullmatch(tail);rates=None
    consumed=[i];branch_relation=None
    if m and not block["continuation_lines"]:
        raw=m["sanction"];start=off+p["tail_offset"]+m.start("sanction")
        ds=list(DAILY.finditer(raw))
        if len(ds)>1 or (ds and ds[0].end()!=len(raw)):return None,"unsupported_continuing_tail"
        d=ds[0] if ds else None
        base=raw[:d.start()] if d else raw
        ts=tiers(ls,i,start,base)
        if ts is None:return None,"unsupported_sanction_grammar"
        if d:
            cap=fine_value(d["cap"])
            if not isinstance(cap,int) or not 0<cap<=1000000000 or len(ts)!=1:return None,"unsupported_continuing_scope"
            rates={"maximum_ringgit_per_stated_unit":cap,"unit_literal":d["unit"].lower(),
                "after_conviction_explicit":d["after"] is not None,"part_of_day_explicit":"part" in d["unit"].lower(),
                "source_anchor":anchor(ls,i,start,d.span()),"amount_anchor":anchor(ls,i,start,d.span("cap")),
                "unit_anchor":anchor(ls,i,start,d.span("unit"))}
        grammar="closed_single_line"
    elif BRANCH_TAIL.fullmatch(tail) and len(block["continuation_lines"])==2:
        a,b=block["continuation_lines"];x,y=ACT_BRANCH.fullmatch(ls[a]),ACT_BRANCH.fullmatch(ls[b])
        if not x or not y or x["label"]!="a" or y["label"]!="b" or x["negative"] or not y["negative"] or x["actor"].lower()!=y["actor"].lower() or x["ending"] not in (";","; or") or y["ending"]!=".":return None,"unsupported_actor_branch_grammar"
        bs=[]
        for n,g in ((a,x),(b,y)):
            branch={"condition_literal":g["condition"].lower(),"condition_anchor":anchor(ls,n,0,g.span("condition")),
                "printed_label":g["label"],"literal_terminal_connector":g["ending"]}
            q=tiers(ls,n,g.start("sanction"),g["sanction"],branch)
            if q is None:return None,"unsupported_actor_sanction_grammar"
            bs.extend(q)
        ts=bs;consumed=[i,a,b];grammar="closed_actor_condition_branches"
        branch_relation="literal_complementary_actor_conditions_not_liability_determination"
    else:return None,"unclosed_subsection_or_unsupported_layout"
    observed=[]
    for g in groups:
        targets=[{"section":section,"subsection":n,"target_anchor":anchor(ls,i,off,s),"observed_label_anchor":labels[n]["parent_anchor"]}
                 for n,s in zip(g["targets"],g["target_ranges"])]
        observed.append({"subject_literal":g["subject"],"subject_anchor":anchor(ls,i,off,g["subject_range"]),
            "verb_literal":g["verb"],"trigger_anchor":anchor(ls,i,off,g["trigger_range"]),"targets":targets})
    return {"grammar":grammar,"trigger_kind":p["kind"],"source_parent_anchor":block["parent_anchor"],
        "source_clause_parts":[make_anchor(ls,n,0,len(ls[n])) for n in consumed],
        "actor_target_groups":observed,"group_connectors":[{"literal":v,"anchor":anchor(ls,i,off,s)} for v,s in p["join_ranges"]],
        "qualifier_anchor":anchor(ls,i,off,p["qualifier_range"]) if p["qualifier_range"] else None,
        "declaration_anchor":anchor(ls,i,off,p["declaration_range"]),
        "actor_branch_relation":branch_relation,"sanction_tiers":ts,"continuing_sanction":rates,
        "other_parent_anchors":[b["parent_anchor"] for b in labels.values() if b is not block],
        "qualification":"pinned_extraction_source_local_only","legal_effect":"unresolved","legal_replay_eligible":False},None

def recover(src,d):
    cues=d["v86"]["cue_ledger"]
    require(len(cues)==len({q["id"] for q in cues})==1283,"cue denominator")
    bound=prior_bound(d["v93"],d["v94"],d["v100"],d["v102"])
    bare={r["prior_v86_id"]:r for r in d["v104"]["conditional_offence_dependencies"]}
    require(len(bound)==441 and len(bare)==94 and not bound.intersection(bare),"partition drift")
    require(d["v106"]["counts"]["conditional_dependencies_preserved"]==94 and d["v106"]["counts"]["prior_bound_cues_preserved"]==441,"compound baseline")
    roots={r["source_path"]:r for r in d["v93"]["file_root_inventory"]}
    marks={r["source_path"]:r for r in d["v102"]["root_annotation_overlay"]}
    byline=defaultdict(list)
    for q in cues:byline[(q["path"],q["cue_anchor"]["line"])].append(q)
    result={};clauses=[];seen=set();negative=False
    for (p,n),group in sorted(byline.items()):
        residual=[q for q in group if q["id"] not in bound and q["id"] not in bare]
        if not residual:continue
        ls,b,digest=src.get(p);root=roots[p];section=root["file_section"]
        require(root["source_blob"]==b and root["source_sha256"]==digest,"source pin")
        for q in group:
            require(q["id"]==exact_id(q) and q["blob"]==b,"cue identity")
            restored(ls,q["cue_anchor"]);restored(ls,q["target_anchor"])
        labels=scope_blocks(ls,section,root,marks.get(p))
        block=None if labels is None else next((v for v in labels.values() if v["line"]==n-1),None)
        observation=None
        if len(residual)!=len(group):reason="mixed_prior_dispositions_on_line"
        elif labels is None:reason="root_scope_deferred"
        elif block is None:reason="cue_not_subsection_opening"
        else:
            observation,reason=parse_clause(ls,block,section,labels)
            if observation:
                gs=observation["actor_target_groups"]
                anchors={key(g["targets"][0]["target_anchor"]):g for g in gs}
                qs={key(q["target_anchor"]):q for q in group}
                if len(anchors)!=len(gs) or len(qs)!=len(group) or set(anchors)!=set(qs):
                    observation=None;reason="cue_group_alignment_deferred"
                elif any(q["target"]!={"section":section,"subsection":anchors[k]["targets"][0]["subsection"]} for k,q in qs.items()):
                    observation=None;reason="prior_target_scope_mismatch"
                else:
                    for g in gs:
                        q=qs[key(g["targets"][0]["target_anchor"])]
                        require(g["targets"][0]["target_anchor"]==q["target_anchor"],"first target exact anchor")
                        g["prior_v86_id"]=q["id"]
        if p=="acts/1999/599-consumer-protection/s-024-z.md" and n==3:
            require(observation is None and reason=="root_scope_deferred","merged negative control");negative=True
        if (p,n) in C:
            pin,targets,amounts,daily=C[p,n]
            require(b==pin and observation is not None,"pinned recovery control "+p+":"+str(n)+" "+str(reason))
            require([[t["subsection"] for t in g["targets"]] for g in observation["actor_target_groups"]]==targets,"control target groups "+p)
            require([(t["fine_upper_ringgit"],t["imprisonment_max_months"]) for t in observation["sanction_tiers"]]==amounts,"control amounts "+p)
            rate=observation["continuing_sanction"]
            require((rate["maximum_ringgit_per_stated_unit"] if rate else None)==daily,"control daily "+p)
            seen.add((p,n))
        if observation:
            r=finish({"source_path":p,"source_blob":b,"source_sha256":digest,"source_root_id":root["id"],
                "source_address":{"section":section,"subsection":next(k for k,v in labels.items() if v is block)},
                "prior_v86_ids":[g["prior_v86_id"] for g in observation["actor_target_groups"]],"observation":observation,
                "disposition":"source_local_explicit_sanction_observation","legal_replay_eligible":False})
            clauses.append(r)
            for q in residual:result[q["id"]]=("new_explicit_observation",r["id"],None)
        else:
            require(reason is not None,"missing deferral reason")
            for q in residual:result[q["id"]]=("deferred_retained",None,reason)
        src.cache.pop(p,None)
    require(seen==set(C),"pinned control inventory missing "+repr(sorted(set(C)-seen)))
    require(negative,"merged negative control missing")
    require(len(result)==748 and len({r["id"] for r in clauses})==len(clauses),"residual conservation")
    rows=[]
    for q in cues:
        k=q["id"]
        if k in bound:state,link,reason="prior_bound_preserved",None,None
        elif k in bare:state,link,reason="conditional_dependency_preserved",bare[k]["id"],None
        else:state,link,reason=result[k]
        rows.append(finish({"prior_v86_id":k,"source_path":q["path"],"source_blob":q["blob"],"disposition":state,
            "observation_id":link,"deferred_reason":reason,"legal_replay_eligible":False}))
    c=Counter(r["disposition"] for r in rows)
    recovered=c["new_explicit_observation"];remaining=c["deferred_retained"]
    require(c["prior_bound_preserved"]==441 and c["conditional_dependency_preserved"]==94 and recovered+remaining==748,"partition conservation")
    require(sum(len(r["prior_v86_ids"]) for r in clauses)==recovered and len({k for r in clauses for k in r["prior_v86_ids"]})==recovered,"clause-cue conservation")
    counts={"original_cue_inventory":1283,"prior_bound_preserved":441,"conditional_dependencies_preserved":94,
        "other_residual_screened":748,"new_bound_cues":recovered,"new_distinct_clauses":len(clauses),
        "total_bound_cues":441+recovered,"remaining_unbound_cues":94+remaining,"other_residual_remaining":remaining,
        "new_actor_target_groups":sum(len(r["observation"]["actor_target_groups"]) for r in clauses),
        "new_target_edges":sum(len(g["targets"]) for r in clauses for g in r["observation"]["actor_target_groups"]),
        "new_sanction_tiers":sum(len(r["observation"]["sanction_tiers"]) for r in clauses),
        "new_continuing_clauses":sum(r["observation"]["continuing_sanction"] is not None for r in clauses),
        "new_multi_actor_clauses":sum(len(r["observation"]["actor_target_groups"])>1 for r in clauses),
        "grammar_counts":dict(Counter(r["observation"]["grammar"] for r in clauses)),
        "deferred_reasons":dict(Counter(r["deferred_reason"] for r in rows if r["deferred_reason"])),
        "pinned_positive_controls":len(seen),"pinned_negative_controls":1,
        "automatic_fallback_assignments":0,"confirmed_legal_defects":0,"legal_replay_eligible":0}
    return counts,clauses,rows

def lean_text(counts,clauses):
    out=["namespace CompoundOffenceV107V108",
      "structure Tier where","  fineLower : Option Nat","  fineUpper : Nat","  custody : Option Nat",
      "structure Group where","  cueId : String","  targets : List String",
      "structure Clause where","  groups : List Group","  tiers : List Tier","  daily : Option Nat",
      "def posOpt : Option Nat → Bool","  | none => true","  | some n => decide (0 < n)",
      "def validTier (t : Tier) : Bool := decide (0 < t.fineUpper) && posOpt t.fineLower && posOpt t.custody && (match t.fineLower with | none => true | some n => decide (n ≤ t.fineUpper))",
      "def validClause (c : Clause) : Bool := !c.groups.isEmpty && c.groups.all (fun g => !g.targets.isEmpty) && !c.tiers.isEmpty && c.tiers.all validTier && posOpt c.daily",
      "def cueCount (cs : List Clause) : Nat := cs.foldl (fun n c => n + c.groups.length) 0",
      "def edgeCount (cs : List Clause) : Nat := cs.foldl (fun n c => n + c.groups.foldl (fun m g => m + g.targets.length) 0) 0",
      f"theorem cue_partition : (441 : Nat) + {counts['new_bound_cues']} + 94 + {counts['other_residual_remaining']} = 1283 := by decide",
      "set_option maxRecDepth 4000","set_option maxHeartbeats 2000000"]
    def opt(n):return "none" if n is None else "(some "+str(n)+")"
    for i in range(0,len(clauses),24):
        chunk=clauses[i:i+24];name="chunk_"+str(i//24)
        out.append(f"def {name} : List Clause := [")
        for j,r in enumerate(chunk):
            o=r["observation"]
            gs=", ".join("⟨"+json.dumps(g["prior_v86_id"])+", ["+", ".join(json.dumps(t["section"]+"("+t["subsection"]+")") for t in g["targets"])+"]⟩" for g in o["actor_target_groups"])
            ts=", ".join("⟨"+opt(t["fine_lower_ringgit"])+", "+str(t["fine_upper_ringgit"])+", "+opt(t["imprisonment_max_months"])+"⟩" for t in o["sanction_tiers"])
            daily=opt(o["continuing_sanction"]["maximum_ringgit_per_stated_unit"] if o["continuing_sanction"] else None)
            out.append("  ⟨["+gs+"], ["+ts+"], "+daily+"⟩"+("," if j+1<len(chunk) else ""))
        out+=["]",f"theorem {name}_valid : {name}.all validClause = true := by decide",
              f"theorem {name}_cues : cueCount {name} = {sum(len(r['prior_v86_ids']) for r in chunk)} := by decide",
              f"theorem {name}_edges : edgeCount {name} = {sum(len(g['targets']) for r in chunk for g in r['observation']['actor_target_groups'])} := by decide"]
    return "\n".join(out+["end CompoundOffenceV107V108",""])

class Tests(unittest.TestCase):
    def test_lists(self):
        s="Any person who contravenes subsection (1), (2) or (3A) commits an offence and shall, on conviction, be liable to a fine not exceeding one thousand ringgit."
        d=parse_prefix(s)
        self.assertEqual(d["groups"][0]["targets"],["1","2","3A"])
        self.assertIsNone(parse_prefix(s.replace(" or (3A)",", (3A)")))
        self.assertIsNone(parse_prefix(s.replace("subsection (1)","subsection (1) of Act 5")))
        self.assertIsNone(parse_prefix(s.replace("(3A)","paragraph (3A)")))
    def test_actors(self):
        s="Subject to sections 45 and 46, a data controller who contravenes subsection (1) or a data processor who contravenes subsection (1A) commits an offence and shall, on conviction, be liable to a fine not exceeding one million ringgit."
        d=parse_prefix(s)
        self.assertEqual([g["targets"] for g in d["groups"]],[["1"],["1A"]])
        self.assertEqual(d["join_ranges"][0][0],"or")
        self.assertIsNotNone(d["qualifier_range"])
    def test_bank(self):
        s="Where the Bank fails to comply with subsection (1), it shall be guilty of an offence and shall on conviction be liable to a fine not exceeding five million ringgit."
        self.assertEqual(parse_prefix(s)["kind"],"where_bank")
    def test_scope(self):
        root={"root_state":"single_verified_root"}
        ls=["# Section 1. Test","1. (1) Duty.","(1A) Inserted duty.","(2) Any person who contravenes subsection (1) or (1A) commits an offence and shall, on conviction, be liable to a fine not exceeding ten thousand ringgit."]
        blocks=scope_blocks(ls,"1",root,None)
        r,e=parse_clause(ls,blocks["2"],"1",blocks)
        self.assertIsNone(e);self.assertEqual(len(r["actor_target_groups"][0]["targets"]),2)
        self.assertIsNone(scope_blocks(ls+["2. (1) New root."],"1",root,None))
        self.assertIsNone(scope_blocks(ls+["(1) Repeated."],"1",root,None))
        bad=ls[:-1]+[ls[-1].replace("(1A)","(3A)")]
        b=scope_blocks(bad,"1",root,None)
        self.assertEqual(parse_clause(bad,b["2"],"1",b)[1],"target_label_not_observed")
    def test_exact_daily_and_repeat_alternatives(self):
        root={"root_state":"single_verified_root"}
        ls=["# Section 1. Test","1. (1) Duty.","(2) Subject to subsection (1), a person who contravenes subsection (1) commits an offence and shall, on conviction, be liable to a fine not exceeding ten thousand ringgit or to imprisonment for a term not exceeding five years or to both, and in the case of a continuing offence shall, in addition, be liable to a daily fine not exceeding five hundred ringgit for each day during which the offence continues to be committed."]
        b=scope_blocks(ls,"1",root,None)
        r,e=parse_clause(ls,b["2"],"1",b)
        self.assertIsNone(e)
        self.assertEqual(r["continuing_sanction"]["maximum_ringgit_per_stated_unit"],500)
        self.assertFalse(r["continuing_sanction"]["after_conviction_explicit"])
        ls=["a fine not exceeding one million ringgit and, for a second or subsequent offence, to a fine not exceeding two million ringgit"]
        t=tiers(ls,0,0,ls[0])
        self.assertEqual([x["fine_upper_ringgit"] for x in t],[1000000,2000000])
        self.assertEqual(t[1]["tier"],"second_or_subsequent")
    def test_branches(self):
        ls=["# Section 1. Test","1. (1) Duty.","(2) Any person who contravenes subsection (1) shall be guilty of an offence and shall, on conviction, be liable—",
            "(a) if such person is a body corporate, partnership or society, to a fine not exceeding one million ringgit;",
            "(b) if such person is not a body corporate, partnership or society, to a fine not exceeding one hundred thousand ringgit or to imprisonment for a term not exceeding six months or to both."]
        root={"root_state":"single_verified_root"};b=scope_blocks(ls,"1",root,None)
        r,e=parse_clause(ls,b["2"],"1",b)
        self.assertIsNone(e);self.assertEqual(len(r["sanction_tiers"]),2)
        ls[-1]=ls[-1].replace("not a body corporate","a body corporate")
        self.assertIsNone(parse_clause(ls,b["2"],"1",b)[0])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",nargs="?",type=Path)
    names=("v86","v93","v94","v100","v102","v104","v106")
    for k in names+("output","lean"):p.add_argument("--"+k,type=Path)
    p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:unittest.main(argv=[__file__]);return
    require(all((a.corpus,a.output,a.lean,*[getattr(a,k) for k in names])),"missing inputs")
    src=Sources(a.corpus);rev=git(ROOT,"rev-parse","HEAD")
    raw={k:getattr(a,k).read_bytes() for k in names};d={k:json.loads(v) for k,v in raw.items()}
    for k,v in d.items():require(v["version"]=="v0."+k[1:] and v["corpus_revision"]==PIN and v["research_revision"]==rev,"baseline drift "+k)
    for k in names[:5]:require(d["v104"]["input_hashes"][k]==sha256(raw[k]),"prior input hash "+k)
    require(d["v106"]["input_hashes"]["v104"]==sha256(raw["v104"]),"compound lineage")
    counts,clauses,rows=recover(src,d);lean=lean_text(counts,clauses)
    report={"version":"v0.108","research_revision":rev,"corpus_revision":PIN,"input_hashes":{k:sha256(v) for k,v in raw.items()},
        "counts":counts,"explicit_clause_observations":clauses,"cue_overlay":rows,"lean_sha256":sha256(lean.encode()),
        "limits":"Exact source-local clauses only. Literal actor and target grouping, qualifications, and sanction tiers are not legal liability or applicability determinations. Conditional dependencies preserved, no automatic fallback."}
    out=[a.output.resolve(),a.lean.resolve()]
    require(len(set(out))==2 and all(not x.exists() and x!=src.root and src.root not in x.parents for x in out),"unsafe output")
    with out[0].open("x",encoding="utf-8") as f:json.dump(report,f,separators=(",",":"),ensure_ascii=False);f.write("\n")
    with out[1].open("x",encoding="utf-8") as f:f.write(lean)
    print(json.dumps({"counts":counts,"recovered_examples":[{"path":r["source_path"],"source":r["source_address"],"groups":len(r["prior_v86_ids"]),"grammar":r["observation"]["grammar"]} for r in clauses[:40]],"report_sha256":sha256(out[0].read_bytes())},indent=2))
if __name__=="__main__":main()
