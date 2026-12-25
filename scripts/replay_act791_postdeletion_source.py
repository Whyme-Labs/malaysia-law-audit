#!/usr/bin/env python3
"""Verify the exact AGC 2024 source role alongside the earlier Act 791/851 chain."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from replay_act791_act851_source_chain import (
    SOURCE, TARGET, REV, pinned_corpus, clause2, flat, match, need, replay as earlier_chain,
)

POST_SHA = '6316ef373ddc5491f2e16d39c90e3b6183c6158bf723e4d5bad91e513ae2ac45'
POST_SIZE = 543534
POST_PAGES = 66


def checked_pages(path):
    raw = path.read_bytes()
    need(len(raw) == POST_SIZE and raw.startswith(b'%PDF-') and
         hashlib.sha256(raw).hexdigest() == POST_SHA, 'post-deletion PDF byte pin mismatch')
    result = subprocess.run(['pdftotext','-enc','UTF-8','-layout','-','-'],
                            input=raw, capture_output=True, check=True, timeout=30)
    return result.stdout.decode('utf-8').removesuffix('\f').split('\f')


def verify_post_pages(pages, frozen):
    need(len(pages) == POST_PAGES, 'post-deletion physical page count mismatch')
    cover, toc, source, target = [pages[n - 1] for n in (1, 7, 11, 60)]
    need('Act 791 TOURISM TAX ACT 2017 As at 1 January 2024' in flat(cover) and
         'this text is NOT AN AUTHENTIC TEXT' in flat(cover), 'post-deletion cover identity mismatch')
    match(toc, r'^[ \t]*66\.[ \t]+\(Deleted\)[ \t]*$', 'p7 contents marker')
    start = match(source, r'^[ \t]*3\.[ \t]+\(1\)[ \t]+The Director General shall', 'p11 section 3 opening')
    sub2 = match(source, r'^[ \t]*\(2\)[ \t]+Subject to the general direction', 'p11 subsection 2 boundary')
    need(start.start() < sub2.start(), 'p11 ordering mismatch')
    field = clause2(source, 'p11 post-deletion')
    need(field.endswith('other than those conferred in sections 21 and 66.') and
         field == clause2(frozen[SOURCE], 'pinned corpus source'), 'p11 complete clause/reference identity mismatch')
    mark = match(target, r'^[ \t]*66\.[ \t]+\(Deleted by Act 851\)\.[ \t]*$', 'p60 body deletion marker')
    next_head = match(target, r'^[ \t]*Disputes and appeal[ \t]*$', 'p60 next heading')
    following = match(target, r'^[ \t]*67\.[ \t]+Where any person disputes', 'p60 next body section')
    need(mark.start() < next_head.start() < following.start(), 'p60 marker/next section ordering mismatch')
    need(flat(target[mark.start():next_head.start()]) == flat(frozen[TARGET].split('\n\n',1)[1]),
         'p60 complete deletion marker differs from frozen corpus')


def negative_controls(pages, frozen):
    cases = [
        (1, '1 January 2024','1 January 2023'),
        (1, 'NOT AN AUTHENTIC TEXT','AN AUTHENTIC TEXT'),
        (7, '66.    (Deleted)', '66.    (Repealed)'),
        (11, 'sections 21 and 66.', 'sections 21 and 65.'),
        (11, 'general direction and supervision', 'direction and supervision'),
        (60, '(Deleted by Act 851).','(Deleted).'),
        (60, '(Deleted by Act 851).','(Deleted by Act A1673).'),
        (60, '67. Where any person disputes','68. Where any person disputes'),
    ]
    for n, old, new in cases:
        need(pages[n-1].count(old) == 1, 'control mutation is not unique')
        altered = pages.copy(); altered[n-1] = altered[n-1].replace(old,new)
        try: verify_post_pages(altered, frozen)
        except ValueError: continue
        raise ValueError(f'negative control accepted: p{n}')
    swapped = pages.copy(); swapped[6],swapped[59]=swapped[59],swapped[6]
    try: verify_post_pages(swapped, frozen)
    except ValueError: pass
    else: raise ValueError('contents/body swap accepted')
    return len(cases)+1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--agc-pre-deletion', type=Path, required=True)
    p.add_argument('--agc-post-deletion', type=Path, required=True)
    p.add_argument('--customs-amendment', type=Path, required=True)
    p.add_argument('--corpus', type=Path, required=True)
    args = p.parse_args()
    try:
        pages=checked_pages(args.agc_post_deletion)
        frozen=pinned_corpus(args.corpus)
        verify_post_pages(pages, frozen)
        chain=earlier_chain(args.agc_pre_deletion,args.customs_amendment,args.corpus)
        checks=negative_controls(pages,frozen)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f'BLOCKED: {exc}\n')
    print(json.dumps({'register_reference':'inactive-11','audit_source_chain':chain,
      'post_deletion_act_791':{'source_role':'Updated English text as at 2024-01-01, matching the recorded AGC-source byte pin; not an authentic text',
      'sha256':POST_SHA,'bytes':POST_SIZE,'physical_pages':POST_PAGES,
      'contents_marker_page':7,'section_3_2_page':11,'section_66_body_page':60,
      'source_clause_and_target_marker_match_frozen_corpus':'after layout whitespace normalization',
      'previously_recorded_mirror_pin_matches_exact_qualified_bytes':True},
      'corpus_revision':REV,'semantic_negative_controls_rejected':checks,
      'scope':'Standalone dated source provenance only; no current law, legal effect, classification, or batch coverage claim'},indent=2,sort_keys=True))

if __name__ == '__main__': main()
