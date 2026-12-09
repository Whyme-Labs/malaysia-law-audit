#!/usr/bin/env python3
"""Finite model checks. Hand-encoded statutory abstractions, not legal conclusions.
Absence of an express permission is not a prohibition. Conflicts are scoped to
identical actors, actions and conditions; exceptions are explicit predicates.
"""
import itertools,json,unittest,argparse
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    id:str
    actor:str
    action:str
    modality:str
    requires:tuple
    excludes:tuple=()
    def fires(self,world):return all(world[k] for k in self.requires) and not any(world[k] for k in self.excludes)

def worlds(fields):
    for bits in itertools.product([False,True],repeat=len(fields)):yield dict(zip(fields,bits))

def conflicts(rules,fields):
    witnesses=[]
    for w in worlds(fields):
        active=[r for r in rules if r.fires(w)]
        for a,b in itertools.combinations(active,2):
            if (a.actor,a.action)==(b.actor,b.action) and {a.modality,b.modality}=={'must','must_not'}:
                witnesses.append({'rules':[a.id,b.id],'world':w})
    return witnesses

# Under s4 the residual limb of relevant person mentions authority to make access
# and/or correction requests, not portability-only authorization. This is a
# simplified finite domain of representative situations, not an exhaustive legal taxonomy.
ACTORS={'subject':(True,False),'minor_guardian':(False,True),'incapacity_representative':(False,True),'access_only_agent':(False,True),'correction_only_agent':(False,True),'portability_only_agent':(False,False),'access_and_portability_agent':(False,True),'unrelated_person':(False,False)}

def portability():
    rows=[]
    for actor,(is_subject,relevant_person) in ACTORS.items():
        for w in worlds(['electronic_written_notice','technically_feasible','compatible_format']):
            pre=all(w.values()); by_express_actor=pre and is_subject
            by_definition=pre and (is_subject or relevant_person)
            rows.append(dict(actor=actor,**w,section_43a_express_actor_test=by_express_actor,section_4_definition_role_test=by_definition,different=by_express_actor!=by_definition))
    return {'id':'MY-SEM-0001','type':'candidate_definition_scope_drift','status':'text_verified_interpretation_unresolved','world_count':len(rows),'different_count':sum(r['different'] for r in rows),'witnesses':[r for r in rows if r['different']],'portability_only_no_express_route':[r for r in rows if r['actor']=='portability_only_agent' and r['electronic_written_notice'] and r['technically_feasible'] and r['compatible_format']], 'assumptions':['No exemptions; other request requirements are assumed satisfied.','The role test based on s4 is a comparator, not an independently granted statutory permission.','A false express-actor test is not a prohibition. Actual agency law, authority and applicable regulations or guidance are not modeled.'], 'sources':['https://pdp.gov.my/wp-content/uploads/2026/10/Akta-709-cetakan-semula-2026-BI.pdf#page=15','https://pdp.gov.my/wp-content/uploads/2026/10/Akta-709-cetakan-semula-2026-BI.pdf#page=48','https://pdp.gov.my/wp-content/uploads/2026/10/Akta-709-cetakan-semula-2026-BI.pdf#page=34','https://pdp.gov.my/wp-content/uploads/2026/10/Akta-709-cetakan-semula-2026-BI.pdf#page=38']}

def breach():
    fields=['reason_to_believe_breach','significant_harm']
    rs=[Rule('12B(1)','controller','notify_commissioner','must',('reason_to_believe_breach',)),Rule('12B(2)','controller','notify_subject','must',('reason_to_believe_breach','significant_harm'))]
    negative_control=conflicts(rs,fields)
    synthetic=Rule('SYNTHETIC','controller','notify_subject','must_not',('reason_to_believe_breach','significant_harm'))
    positive_control=conflicts(rs+[synthetic],fields)
    return {'id':'PDPA-12B','modeled_worlds':4,'actual_conflicts':negative_control,'synthetic_conflicts':positive_control,'note':'s12B(3) explicitly penalizes breach of (1), but no claim about other enforcement mechanisms or timing. The conflict engine covers only these manually specified obligations; it does not validate all legal exceptions.','source':'https://pdp.gov.my/wp-content/uploads/2026/10/Akta-709-cetakan-semula-2026-BI.pdf#page=23'}

def report():return {'scope':'Hand-encoded bounded models; logical witnesses are conditional on abstractions, not legal judgments.','portability':portability(),'breach':breach()}

class Tests(unittest.TestCase):
    def test_witness(self):self.assertEqual(portability()['world_count'],64);self.assertEqual(portability()['different_count'],5)
    def test_actor_gap(self):self.assertFalse(portability()['portability_only_no_express_route'][0]['section_4_definition_role_test'])
    def test_actual_no_conflict(self):self.assertEqual(breach()['actual_conflicts'],[])
    def test_mutation(self):self.assertEqual(len(breach()['synthetic_conflicts']),1)
    def test_different_actor(self):
        rs=[Rule('a','A','x','must',('p',)),Rule('b','B','x','must_not',('p',))];self.assertEqual(conflicts(rs,['p']),[])
    def test_exception(self):
        rs=[Rule('a','A','x','must',('p',),('e',)),Rule('b','A','x','must_not',('p','e'))];self.assertEqual(conflicts(rs,['p','e']),[])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.self_test:unittest.main(argv=['bounded_logic.py'],verbosity=2)
    else:
        s=json.dumps(report(),indent=2)+'\n';a.output.write_text(s) if a.output else print(s)
