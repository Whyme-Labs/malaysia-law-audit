#!/usr/bin/env python3
"""Reproduce v0.7 source checks on the pinned local corpus; output metadata only."""
import argparse, json, sys, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from amendment_context import nested_ops, blob_sha, resolve_commencement, gate_status, load_registry

PIN='e2e0370cae38ddf8a944581bbabdbce4c56377a6'
CASES=[
    ('acts/2022/a1648-occupational-safety-and-health-amendment/s-025.md','1f81289e2391a5db91c356c01ac81fcdbabf9386', [('27A',13),('27B',21),('27C',25),('27D',35),('27E',65),('27F',71),('27G',79)]),
    ('acts/2022/a1648-occupational-safety-and-health-amendment/s-032.md','25ca47c2943e031e4a16e30b8bd63294bfd83a3d', [('31B',11),('31C',21),('31D',29),('31E',33),('31F',53)]),
    ('acts/2023/a1682-criminal-procedure-code-amendment/s-002.md','cb552546b6450bee373174bffd4e42dd14372dfd', [('98A',9)]),
    ('acts/2024/a1727-personal-data-protection-amendment/s-006.md','ea7cacf1c819b922aa154ecfe43745dc09a67307', [('12A',11),('12B',21)]),
]
COMMENCEMENT={
    'A1667':'acts/2022/a1667-national-forestry-amendment/s-001.md',
    'A1727':'acts/2024/a1727-personal-data-protection-amendment/s-001.md',
}


def validate(repo):
    head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    if head!=PIN:raise ValueError(f'Expected pinned revision {PIN}, found {head}')
    cases=[]
    for path,sha,expected in CASES:
        raw=(repo/path).read_bytes()
        if blob_sha(raw)!=sha:raise ValueError(f'Blob hash mismatch: {path}')
        found,reason=nested_ops(raw.decode('utf-8-sig'))
        if reason or found!=expected:raise ValueError(f'Unexpected extraction: {path}, {reason}, {found}')
        cases.append({'path':path,'blob_sha1':sha,'sections':[{'id':k,'line':n} for k,n in found]})
    reg=load_registry(); checks=[]
    def check(act,sec,metadata,day,region,want,want_gate):
        raw=(repo/COMMENCEMENT[act]).read_bytes()
        result=resolve_commencement(act,sec,metadata,day,region,raw,reg)
        if result['status']!=want or gate_status(result)!=want_gate:raise ValueError(f'Commencement mismatch: {act} {sec} {day} {region}: {result}')
        checks.append({'act':act,'section':sec,'as_of':day,'jurisdiction':region,'status':want,'gate':want_gate,'effective':result['effective']})
    for region,start,before in [('perlis','2023-04-01','2023-03-31'),('kuala-lumpur','2025-02-01','2025-01-31'),('labuan','2025-02-01','2025-01-31'),('putrajaya','2025-02-01','2025-01-31')]:
        check('A1667','3','2025-02-01',before,region,'not_yet_effective','not_yet_effective')
        check('A1667','3','2025-02-01',start,region,'effective','regional_snapshot_required')
    check('A1667','3','2025-02-01','2026-12-09',None,'jurisdiction_required','jurisdiction_required')
    check('A1667','3','2025-02-01','2026-12-09','selangor','jurisdiction_unverified','jurisdiction_unverified')
    for sections,start,before in [(('7','11','13','14'),'2025-01-01','2024-12-31'),(('2','3','4','5','8','10','12'),'2025-04-01','2025-03-31'),(('6','9'),'2025-06-01','2025-05-31')]:
        for sec in sections:
            check('A1727',sec,'2024-12-24',before,None,'not_yet_effective','not_yet_effective')
            check('A1727',sec,'2024-12-24',start,None,'effective',None)
    return {'revision':head,'nested_cases':cases,'nested_sections':sum(len(x['sections']) for x in cases),'commencement_checks':checks,'commencement_check_count':len(checks),'scope':'Pinned source extraction and commencement evidence only; not legal validity or regional consolidation.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    s=json.dumps(validate(a.repo),indent=2)+'\n'
    if a.output:a.output.write_text(s,encoding='utf-8')
    else:print(s,end='')
