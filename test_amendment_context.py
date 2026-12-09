"""Tests for scoped commencement and nested insertion screening."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from amendment_context import nested_ops, blob_sha, load_registry, resolve_commencement, gate_status
from amendment_audit import audit


def container(kind='Part', name='VIa', ids=('27a', '27b'), same_line=False):
    intro = f'2. The Example Act [Act 123] is amended by inserting after {kind} VI the following {kind.lower()}:'
    quote = f'“{kind} {name}\n\nSYNTHETIC HEADING\n\n'
    quote += '\n\n'.join(f'{i}. (1) Synthetic “defined term”.\n\n(2) See section 999.' for i in ids)
    return f'# Section 2. New {kind} {name}\n\n{intro}' + (' ' if same_line else '\n\n') + quote + '”.\n'


class AmendmentContextTests(unittest.TestCase):
    def test_parts(self):
        self.assertEqual([k for k, _ in nested_ops(container(ids=tuple(f'27{c}' for c in 'abcdefg')))[0]], [f'27{c}' for c in 'ABCDEFG'])
        self.assertEqual([k for k, _ in nested_ops(container(name='VIIa', ids=tuple(f'31{c}' for c in 'bcdef')))[0]], [f'31{c}' for c in 'BCDEF'])

    def test_same_line_chapter(self):
        self.assertEqual([k for k, _ in nested_ops(container('Chapter', 'Xa', ('98a',), True))[0]], ['98A'])

    def test_division(self):
        self.assertEqual([k for k, _ in nested_ops(container('Division', '1a', ('12a','12b')))[0]], ['12A','12B'])
        t=container('Division','1a',('12a','12b')).replace('New Division 1a','New Division 1a of Part II').replace('is amended by','is amended in Part II by')
        self.assertEqual([k for k, _ in nested_ops(t)[0]], ['12A','12B'])
        self.assertEqual(nested_ops(t.replace('in Part II by','in Part III by'))[1],'container_parent_mismatch')

    def test_provenance(self):
        t = container()
        for key, line in nested_ops(t)[0]:
            self.assertTrue(t.splitlines()[line-1].upper().startswith(key+'. '))

    def test_invalid_containers(self):
        cases = [container().replace('“Part VIa','“Part VIIa'), container().replace('”.',''), container(ids=('27a','27a')), container(ids=('27a','27c')), container().replace('SYNTHETIC HEADING','ILLUSTRATIONS'), container()+'Another operation.', container().replace('by inserting','by deleting')]
        for t in cases:
            with self.subTest(t=t[:120]):
                ops, reason = nested_ops(t)
                self.assertEqual(ops, [])
                self.assertIsNotNone(reason)

    def test_ordinary_heading(self):
        self.assertEqual(nested_ops('# Section 2. New section 7\n\n2. Text.'), ([], None))

    def test_nested_quote_ignored(self):
        t = container().replace('27a. (1)', '“Quoted example\n777. Not a section.”\n27a. (1)')
        self.assertEqual([k for k, _ in nested_ops(t)[0]], ['27A','27B'])

    def test_registry_dates(self):
        # Synthetic source bytes with pinned schema; no statutory text redistributed.
        raw=b'Synthetic commencement clause'
        registry=load_registry()
        for profile in registry.values(): profile['commencement_blob_sha1']=blob_sha(raw)
        def r(act, s, day, region=None):
            return resolve_commencement(act,s,'2024-12-24',day,region,raw,registry)
        for region, start, before in [('perlis','2023-04-01','2023-03-31'),('kuala-lumpur','2025-02-01','2025-01-31'),('labuan','2025-02-01','2025-01-31'),('putrajaya','2025-02-01','2025-01-31')]:
            self.assertEqual(r('A1667','3',before,region)['status'],'not_yet_effective')
            self.assertEqual(r('A1667','3',start,region)['status'],'effective')
            self.assertEqual(gate_status(r('A1667','3',start,region)),'regional_snapshot_required')
        self.assertEqual(r('A1667','3','2026-12-09','selangor')['status'],'jurisdiction_unverified')
        self.assertEqual(r('A1667','3','2026-12-09')['status'],'jurisdiction_required')
        for sections,start,before in [(('7','11','13','14'),'2025-01-01','2024-12-31'),(('2','3','4','5','8','10','12'),'2025-04-01','2025-03-31'),(('6','9'),'2025-06-01','2025-05-31')]:
            for s in sections:
                self.assertEqual(r('A1727',s,before)['status'],'not_yet_effective')
                self.assertEqual(r('A1727',s,start)['status'],'effective')
                self.assertEqual(r('A1727',s,start)['effective'],start)
        self.assertEqual(r('A1727','1','2026-12-09')['status'],'section_schedule_unverified')

    def test_partial_excluded_and_overlap(self):
        raw=b'Synthetic local adoption'
        rule={'jurisdictions':['example'],'sections':['4'],'effective':'2025-01-01','adoption':'partial','instrument':'synthetic','sources':[]}
        registry={'A1':{'mode':'territorial','sources':[],'commencement_blob_sha1':blob_sha(raw),'rules':[rule]}}
        def r():return resolve_commencement('A1','4','2025-01-01','2026-01-01','example',raw,registry)
        self.assertEqual(gate_status(r()),'partial_adoption_review')
        rule['adoption']='excluded'
        self.assertEqual(gate_status(r()),'excluded_from_adoption')
        registry['A1']['rules'].append(dict(rule))
        self.assertEqual(gate_status(r()),'overlapping_commencement_rules')

    def test_source_mismatch_and_unknown_schedule(self):
        self.assertEqual(resolve_commencement('A1667','3','2025-02-01','2026-12-09','perlis',b'wrong',load_registry())['status'],'registry_source_mismatch')
        self.assertEqual(resolve_commencement('A1','2','2025-01-01','2026-01-01',None,b'Minister may appoint different dates for different provisions.',{})['status'],'section_schedule_unverified')
        self.assertEqual(resolve_commencement('A2','2','2025-01-01','2026-01-01','example',b'Not in force unless adopted by the Legislature of the State.',{})['status'],'jurisdiction_unverified')

    def test_local_checkout_integration(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp); base=root/'acts'/'2000'/'123-example'; am=root/'acts'/'2025'/'a1-example-amendment'
            base.mkdir(parents=True);am.mkdir(parents=True)
            (base/'README.md').write_text('In force: 2000-01-01')
            (base/'s-001.md').write_text('# Section 1\n1. Example.')
            (am/'README.md').write_text('In force: 2025-01-01')
            (am/'s-002.md').write_text(container())
            (am/'s-003.md').write_text(container().replace('“Part VIa','“Part II'))
            r=audit(root,'2026-01-01')
            self.assertEqual(r['counts'],{'candidate_missing_insertion':2})
            self.assertEqual({x['target'] for x in r['operations']},{'27A','27B'})
            self.assertEqual(r['unparsed_nested'][0]['reason'],'container_header_mismatch')
            self.assertTrue(all(x['amendment_evidence']['extraction']=='nested_container' for x in r['operations']))
            (am/'s-001.md').write_text('Not in force unless adopted by the Legislature of the State.')
            self.assertEqual(audit(root,'2026-01-01')['counts'],{'jurisdiction_required':2})
            self.assertEqual(audit(root,'2026-01-01','example')['counts'],{'jurisdiction_unverified':2})


if __name__ == '__main__':
    unittest.main(verbosity=2)
