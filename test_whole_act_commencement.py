"""Regression checks for evidence-backed whole-Act commencement notices."""
from datetime import date, timedelta
from pathlib import Path
import json
import unittest
from amendment_context import load_registry, resolve_commencement, gate_status, blob_sha

CASES = (
    ('A1534', '2017-10-06', ('8','16','18','25','27','31','37','48'), 'be30718081dae907f337fdd5c66adedaf645c77b'),
    ('A1604', '2020-06-01', ('13','15','16','17','18'), 'bb394e17476b9faed19099bf68e125a964cd5d65'),
)

class WholeActCommencementTests(unittest.TestCase):
    def test_registry_coverage_and_boundaries(self):
        for act, start, sections, expected_hash in CASES:
            with self.subTest(act=act):
                raw = b'Synthetic test source'
                registry = load_registry()
                self.assertEqual(registry[act]['commencement_blob_sha1'], expected_hash)
                self.assertEqual(set(registry[act]['rules'][0]['sections']), set(sections))
                registry[act]['commencement_blob_sha1'] = blob_sha(raw)
                before = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
                for section in sections:
                    r = resolve_commencement(act, section, '1900-01-01', before, None, raw, registry)
                    self.assertEqual(r['status'], 'not_yet_effective')
                    self.assertEqual(r['effective'], start)
                    r = resolve_commencement(act, section, '1900-01-01', start, None, raw, registry)
                    self.assertEqual(r['status'], 'effective')
                    self.assertIsNone(gate_status(r))
                    self.assertEqual(r['effective'], start)

    def test_source_mismatch_and_unmapped(self):
        raw = b'Synthetic test source'
        for act, start, sections, _ in CASES:
            registry = load_registry()
            self.assertEqual(resolve_commencement(act, sections[0], None, start, None, raw, registry)['status'], 'registry_source_mismatch')
            registry[act]['commencement_blob_sha1'] = blob_sha(raw)
            self.assertEqual(resolve_commencement(act, '999', None, start, None, raw, registry)['status'], 'section_schedule_unverified')

if __name__ == '__main__':
    unittest.main(verbosity=2)
