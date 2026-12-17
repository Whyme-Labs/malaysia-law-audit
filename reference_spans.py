#!/usr/bin/env python3
"""Recover exact lexical spans for the frozen v0.7 candidate inventory.
This is an identity upgrade, not a change to the scanner or to legal conclusions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from corpus_scan import REF, ID, INTERNAL, EXTERNAL, screen_folder
from reference_context import embedded_context

ROOT = Path(__file__).resolve().parent
BASE = 'results/2026-12-09-e2e0370cae38-v06-v07/structural'
PIN = 'e2e0370cae38ddf8a944581bbabdbce4c56377a6'
BASE_TREE = '2d70b73541dff8a0a73494efe24a529f91f5d8cb'
KINDS = {'missing_from_snapshot', 'inactive_or_empty_target'}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

def sha256(raw):
    return hashlib.sha256(raw).hexdigest()

def git_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')

def line_key(c):
    return (c['source'], c['line'], c['target'], c['source_sha256'])

def match_spans(raw, candidates, *, article, source, source_blob, revision):
    """Match frozen rows to the original regex's ordered token offsets.
    Offsets are half-open, line-relative, with the initial UTF-8 BOM removed.
    No text is returned, only source metadata and positions.
    """
    digest = sha256(raw)
    require(git_blob(raw) == source_blob, 'Blob drift: ' + source)
    lines = raw.decode('utf-8-sig').splitlines()
    start = 1 if lines and lines[0].startswith('#') else 0
    contexts = embedded_context(lines[start:])
    by_line = defaultdict(list)
    for ordinal, c in candidates:
        require(c['source'] == source and c['source_sha256'] == digest, 'Source hash drift: ' + source)
        require(c['kind'] in KINDS, 'Unsupported candidate kind')
        require(isinstance(c['line'], int) and start < c['line'] <= len(lines), 'Invalid candidate line: ' + source)
        require(c['scope'] in {'explicit_internal', 'unqualified'}, 'Unsupported scope')
        by_line[c['line']].append((ordinal, c))
    result = []
    for n, rows in sorted(by_line.items()):
        line = lines[n - 1]
        require(n - 1 - start not in contexts, 'Deferred context marked candidate: ' + source)
        requested = Counter((c['scope'], c['target']) for _, c in rows)
        found = []
        for m in REF.finditer(line):
            if m['kind'].lower().startswith('article') != article:
                continue
            after = line[m.end():]
            scope = 'explicit_internal' if INTERNAL.match(after) else 'external_or_uncertain' if EXTERNAL.match(after) else 'unqualified'
            for token in ID.finditer(m['ids']):
                target = token.group().upper()
                if (scope, target) not in requested:
                    continue
                a, b = m.start('ids') + token.start(), m.start('ids') + token.end()
                require(line[a:b].upper() == target, 'Invalid recovered token')
                found.append((scope, target, a, b, m.start(), m.end()))
        require(Counter((s, t) for s, t, *_ in found) == requested,
                f'Token multiplicity mismatch: {source}:{n}')
        require([(c['scope'], c['target']) for _, c in rows] == [(s,t) for s,t,*_ in found],
                f'Frozen occurrence order mismatch: {source}:{n}')
        for (ordinal, c), (_, _, a, b, ma, mb) in zip(rows, found):
            identity = [revision, source, source_blob, n, a, b]
            result.append({
                **c, 'source_blob': source_blob, 'baseline_candidate_index': ordinal,
                'occurrence_id': sha256(canonical(identity)),
                'token_span_codepoints': [a,b],
                'token_span_utf8_bytes': [len(line[:a].encode()),len(line[:b].encode())],
                'reference_span_codepoints': [ma,mb],
                'review_required': True, 'ir_eligible': False,
            })
    require(len(result) == len(candidates), 'Candidate conservation failed')
    require(len({r['occurrence_id'] for r in result}) == len(result), 'Source span identity collision')
    return sorted(result, key=lambda row: row['baseline_candidate_index'])

def run(corpus, output):
    corpus = corpus.resolve(strict=True)
    output = output.resolve()
    require(output != corpus and corpus not in output.parents, 'Output must be outside corpus')
    require(not output.exists(), 'Output already exists')
    require(git(corpus, 'rev-parse', 'HEAD') == PIN, 'Corpus revision mismatch')
    require(not git(corpus, 'status', '--porcelain'), 'Corpus not clean')
    require(git(ROOT, 'rev-parse', 'HEAD:' + BASE) == BASE_TREE, 'Frozen baseline tree mismatch')
    require(not git(ROOT, 'status', '--porcelain', '--', BASE), 'Frozen baseline working tree drift')
    baseline = ROOT / BASE
    summary = json.loads((baseline / 'summary.json').read_text())
    require(summary['revision'] == PIN, 'Baseline corpus revision mismatch')
    require(summary['candidate_counts'] == {'inactive_or_empty_target': 19, 'missing_from_snapshot': 440}, 'Unexpected baseline totals')
    reports = sorted((baseline / 'instruments').rglob('*.json'))
    require(len(reports) == summary['instrument_count'] == 671, 'Instrument cardinality drift')
    source_tree = {}
    raw_tree = subprocess.check_output(['git', '-C', str(corpus), 'ls-tree', '-rz', 'HEAD'])
    for entry in raw_tree.split(b'\0'):
        if not entry:
            continue
        meta, path = entry.split(b'\t', 1)
        _, typ, oid = meta.split()
        if typ == b'blob':
            source_tree[path.decode('utf-8')] = oid.decode('ascii')
    inventory = []
    seen = set()
    counts = Counter()
    rows = []
    files_seen = set()
    for report in reports:
        raw = report.read_bytes()
        expected = json.loads(raw)
        instrument = expected['instrument']
        require(instrument not in seen, 'Duplicate instrument: ' + instrument)
        seen.add(instrument)
        folder = (corpus / instrument).resolve(strict=True)
        require(corpus in folder.parents, 'Instrument outside corpus')
        # Exact full-instrument replay confirms status, order and multiplicity, not just counts.
        actual = screen_folder(folder, corpus)
        if actual != expected:
            keys = sorted(k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k))
            raise ValueError(f'Frozen structural replay differs: {instrument}: {keys}')
        by_source = defaultdict(list)
        for i, c in enumerate(expected['candidates']):
            require(c['kind'] in KINDS, 'Unexpected frozen candidate kind')
            counts[c['kind']] += 1
            by_source[c['source']].append((i, c))
        for source, candidates in sorted(by_source.items()):
            p = (corpus / source).resolve(strict=True)
            require(p.parent == folder and corpus in p.parents, 'Candidate source outside instrument')
            require(source in source_tree, 'Candidate source not in pinned tree')
            files_seen.add(source)
            found = match_spans(p.read_bytes(), candidates, article=instrument == 'constitution',
                                source=source, source_blob=source_tree[source], revision=PIN)
            for row in found:
                row['instrument'] = instrument
                row['baseline_report'] = report.relative_to(ROOT).as_posix()
                row['baseline_report_blob'] = git_blob(raw)
                rows.append(row)
        inventory.append({'instrument': instrument, 'report_blob': git_blob(raw), 'candidate_count': len(expected['candidates'])})
    actual_instruments = {'constitution'} | {
        f.relative_to(corpus).as_posix() for f in (corpus / 'acts').glob('*/*')
        if f.is_dir() and re.match(r'^\d+-', f.name)
    }
    require(seen == actual_instruments, 'Frozen inventory differs from source folders')
    rows.sort(key=lambda r: (r['instrument'], r['baseline_candidate_index']))
    require(dict(counts) == summary['candidate_counts'], 'Candidate total drift')
    require(len(rows) == len({r['occurrence_id'] for r in rows}) == 459, 'Global span identity collision')
    missing_groups = defaultdict(list)
    for row in rows:
        if row['kind'] == 'missing_from_snapshot':
            missing_groups[line_key(row)].append(row)
    collisions = [{'source': k[0], 'line': k[1], 'target': k[2], 'source_sha256': k[3],
                   'occurrence_ids': [r['occurrence_id'] for r in group],
                   'token_spans': [r['token_span_codepoints'] for r in group]}
                  for k, group in sorted(missing_groups.items()) if len(group) > 1]
    require(len(missing_groups) == 428 and len(collisions) == 11 and
            sum(len(x['occurrence_ids']) for x in collisions) == 23, 'Repeated-reference diagnostics drift')
    report = {
        'version': 'v0.29', 'corpus_revision': PIN, 'frozen_baseline_tree': BASE_TREE,
        'research_revision': git(ROOT, 'rev-parse', 'HEAD'),
        'scope': 'Exact lexical identity only; original scanner classifications preserved; no legal confirmation.',
        'offsets': 'zero-based half-open offsets within UTF-8-sig decoded lines; byte offsets exclude BOM and line terminator',
        'counts': {'instrument_reports_replayed': len(inventory), 'source_files': len(files_seen),
                   'candidate_occurrences': len(rows), 'unique_span_ids': len(rows),
                   'missing': counts['missing_from_snapshot'], 'inactive': counts['inactive_or_empty_target'],
                   'repeated_missing_key_groups': len(collisions), 'repeated_missing_occurrences': 23},
        'collision_groups': collisions, 'inventory': inventory, 'occurrences': rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, indent=2, ensure_ascii=False).encode() + b'\n'
    with output.open('xb') as f:
        f.write(payload)
    print(json.dumps({'counts': report['counts'], 'report_sha256': sha256(payload),
                      'collision_groups': collisions, 'scope': report['scope']}, indent=2))

class Tests(unittest.TestCase):
    def setUp(self):
        self.raw = '\ufeff# Section 1\né section 205; section 205 of this Act; sections 205 and 206; section 205 of another Act.\n'.encode()
        self.source = 'acts/2000/1-demo/s-001.md'
        self.rows = [(i, {'source': self.source, 'source_sha256': sha256(self.raw), 'line': 2,
                         'target': target, 'kind': 'missing_from_snapshot', 'scope': scope, 'target_paths': []})
                     for i, (target, scope) in enumerate([('205','unqualified'), ('205','explicit_internal'), ('205','unqualified'), ('206','unqualified')])]
    def recover(self, rows=None, raw=None, article=False):
        raw = self.raw if raw is None else raw
        return match_spans(raw, self.rows if rows is None else rows, article=article, source=self.source,
                           source_blob=git_blob(raw), revision=PIN)
    def test_repeated_and_scope(self):
        r = self.recover()
        self.assertEqual(len({x['occurrence_id'] for x in r}), 4)
        self.assertEqual([x['scope'] for x in r], [x[1]['scope'] for x in self.rows])
        self.assertEqual(r[0]['token_span_codepoints'], [10,13])
        self.assertEqual(r[0]['token_span_utf8_bytes'], [11,14])
    def test_missing_occurrence(self):
        with self.assertRaisesRegex(ValueError, 'multiplicity'):
            self.recover(self.rows[1:])
    def test_duplicate_occurrence(self):
        with self.assertRaisesRegex(ValueError, 'multiplicity'):
            self.recover(self.rows + [self.rows[0]])
    def test_reordered_occurrence(self):
        with self.assertRaisesRegex(ValueError, 'order'):
            self.recover([self.rows[1], self.rows[0], *self.rows[2:]])
    def test_source_hash_drift(self):
        with self.assertRaisesRegex(ValueError, 'hash drift'):
            self.recover(raw=self.raw + b'\n')
    def test_wrong_article_scope(self):
        with self.assertRaisesRegex(ValueError, 'multiplicity'):
            self.recover(article=True)
    def test_header_exclusion(self):
        bad = [(0, {**self.rows[0][1], 'line':1})]
        with self.assertRaisesRegex(ValueError, 'Invalid candidate line'):
            self.recover(bad)
    def test_no_raw_text(self):
        r = self.recover()
        self.assertNotIn('another Act', json.dumps(r))
        self.assertNotIn('of this Act', json.dumps(r))
    def test_context_exclusion(self):
        raw = '# Section 1\n1. Act amended by inserting the following:\n“section 205.”\n'.encode()
        rows = [(0, {**self.rows[0][1], 'source_sha256': sha256(raw), 'line':3})]
        with self.assertRaisesRegex(ValueError, 'Deferred context'):
            self.recover(rows, raw)
    def test_blob_drift(self):
        with self.assertRaisesRegex(ValueError, 'Blob drift'):
            match_spans(self.raw, self.rows, article=False, source=self.source,
                        source_blob='0'*40, revision=PIN)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus', nargs='?', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    if args.self_test:
        unittest.main(argv=['reference_spans.py'], verbosity=2)
    elif not args.corpus or not args.output:
        p.error('supply corpus and --output or --self-test')
    else:
        run(args.corpus, args.output)
