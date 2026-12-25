#!/usr/bin/env python3
"""Five exact Act 613 footnote/header boundaries; no text deletion or classification."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import replay_act613_header_census as base

# Physical even page; exact nonempty layout-line roster, footnote start,
# footnote marker offsets and star counts, digest of untouched note block;
# exact bbox row roster and note start; body-end/note-start/note-end in mpt.
# These five are separately image-reviewed fixtures, NOT automatic note rules.
SPECS = {
    16: (29, 28, ((0, 1),), '53630a81aec11e74993fe2f75ef8326a96621104cb3b8ab4e79ac09cd1656ad2', 31, 30, (637872, 683916, 692817)),
    18: (34, 30, ((0, 1), (1, 2)), 'd419ae46fbed553647d95f4d479ec230b64cc7b426a27f38b94425e59531a6c9', 36, 32, (636072, 655236, 692817)),
    24: (32, 30, ((0, 1),), 'b9bc71da5e452ce89024e66c740bd8f4780500aae76c5e2ec3623c3d203c4064', 34, 32, (634392, 670116, 688257)),
    32: (34, 29, ((0, 1), (2, 2)), '212bc0e09bc4ce69f1ae516b65b5380e591c75b8acadf602754d49527900bb0e', 36, 31, (610252, 647076, 692817)),
    106: (33, 30, ((0, 1), (2, 2)), '0c6b29adf8e3aae2fa57313b4b783b9cf08a53bd28c7cd9d0e00543e6f908d0d', 35, 32, (637872, 664356, 692817)),
}
EXPECTED = {
    ('s-003.md', 163, 20): 17,
    ('s-003.md', 217, 87): 19,
    ('s-007.md', 5, 136): 25,
    ('s-014.md', 7, 367): 33,
    ('s-066-g.md', 3, 66): 107,
}
ROLE = 'running_header_boundary_with_separate_pinned_note_block'
NS = {'x': 'http://www.w3.org/1999/xhtml'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def note_markers(lines):
    result = []
    for i, line in enumerate(lines):
        match = re.match(r'^(\*{1,2})NOTE—', line)
        if match:
            result.append((i, len(match.group(1))))
    return tuple(result)


def page_lines(pdf):
    raw = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', '-', '-'], input=pdf,
                         capture_output=True, check=True, timeout=45).stdout.decode('utf-8')
    pages = raw.split('\f')
    need(len(pages) == 185 and not pages[-1].strip(), 'unexpected layout page count')
    return [[line.strip() for line in page.splitlines() if line.strip()] for page in pages[:-1]]


def pair(page, left, right):
    count, cut, markers, sha, *_ = SPECS[page]
    need(len(left) == count and len(right) >= 4, 'wrong nonempty line roster')
    need(re.fullmatch(rf'{page}\s+Laws of Malaysia\s+ACT 613', left[0]), 'wrong preceding page header')
    need(re.fullmatch(rf'Anti-Money Laundering, Anti-Terrorism\s+{page+1}', right[0])
         and ' '.join(right[1:3]) == base.FRAGMENT, 'wrong following odd-page header')
    need(note_markers(left) == tuple((cut + offset, stars) for offset, stars in markers),
         'wrong bounded note marker roster')
    need(digest('\n'.join(left[cut:])) == sha, 'wrong exact separately retained note block')
    whole = base.windows(' '.join(left[1:]), ' '.join(right[3:]))
    body = base.windows(' '.join(left[1:cut]), ' '.join(right[3:]))
    need(whole is not None and body is not None and whole != body, 'no demonstrated note interruption')
    # Keep the right-side exact window unchanged. Nothing is edited in either source.
    need(whole[1] == body[1], 'unexpected change to right-side body window')
    return (page+1, ROLE, body)


def decimal_mpt(value):
    return int((Decimal(value) * 1000).quantize(Decimal('1')))


def bbox_rows(pdf, page):
    raw = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox-layout', '-', '-'],
                         input=pdf, capture_output=True, check=True, timeout=30).stdout
    root = ET.fromstring(raw)
    pages = root.findall('.//x:page', NS)
    need(len(pages) == 1 and decimal_mpt(pages[0].attrib['height']) == 728640
         and decimal_mpt(pages[0].attrib['width']) == 516240, 'unexpected physical page geometry')
    result = []
    for line in pages[0].findall('.//x:line', NS):
        text = ' '.join(w.text or '' for w in line.findall('x:word', NS))
        result.append((text, decimal_mpt(line.attrib['yMin']), decimal_mpt(line.attrib['yMax'])))
    return result


def geometry(page, rows):
    _, _, markers, _, count, cut, positions = SPECS[page]
    need(len(rows) == count and 1 <= cut < count, 'unexpected bbox line roster')
    need(note_markers([r[0] for r in rows]) == tuple((cut+offset, stars) for offset, stars in markers),
         'unexpected bbox marker roster')
    body_end, note_start, note_end = rows[cut-1][2], rows[cut][1], rows[-1][2]
    need((body_end, note_start, note_end) == positions, 'unexpected pinned note bounds')
    notes = rows[cut:]
    need(note_start >= 640000 and note_end < 728640 and note_start-body_end >= 15000,
         'not a separately spaced page-bottom block')
    need(12000 < rows[cut-1][2]-rows[cut-1][1] < 15000
         and all(8000 < hi-lo < 10000 for _, lo, hi in notes)
         and all(a[2] < b[1] for a,b in zip(notes,notes[1:])),
         'unexpected body/note type height or note order')
    return {'unit':'millipoint', 'preceding_body_bottom':body_end,
            'note_top':note_start, 'note_bottom':note_end,
            'note_line_count':len(notes), 'note_marker_count':len(markers)}


def identity(row):
    return (row['file'],row['line'],row['codepoints'][0])


def checked_mapping(rows, original, expanded):
    before = base.match_rows(rows, original)
    after = base.match_rows(rows, expanded)
    need(len(before) == len(after) == 65, 'literal roster changed')
    changes = {}
    remaining = []
    for a,b in zip(before, after):
        key = identity(a)
        need(identity(b) == key, 'changed occurrence ordering')
        if a == b:
            if a['evidence_status'] != 'unique_two_sided_match':
                remaining.append(key)
            continue
        need(a['evidence_status'] == 'unresolved_no_exact_window'
             and a['printed_match_candidates'] == [] and key in EXPECTED,
             'old census outcome changed outside the five explicit held rows')
        need(b['evidence_status'] == 'unique_two_sided_match'
             and b['printed_match_candidates'] == [{'page': EXPECTED[key], 'role': ROLE}],
             'supplemental identity is ambiguous or has wrong page/role')
        changes[key] = b
    need(set(changes) == set(EXPECTED) and len(remaining) == 13, 'unexpected supplemental roster')
    return changes, remaining


def refuse(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('negative control accepted')


def controls(pages, geometry_rows, rows, original, new):
    count = 0
    for page in SPECS:
        left,right = pages[page-1],pages[page]
        cut = SPECS[page][1]
        bad = left.copy(); bad[cut] = bad[cut].replace('NOTE—','NOTES—',1)
        refuse(pair,page,bad,right); count+=1
        bad = left.copy(); bad[-1] += ' MUTATED'
        refuse(pair,page,bad,right); count+=1
        refuse(pair,page,left[:cut],right); count+=1
        bad = right.copy(); bad[0] += ' MUTATED'
        refuse(pair,page,left,bad); count+=1
        bad = geometry_rows[page].copy(); t,lo,hi=bad[-1]; bad[-1]=(t,lo,hi+2000)
        refuse(geometry,page,bad); count+=1
    # Wrong-side, missing and duplicate candidates must never qualify,
    # even if a single side of the original/other window still matches.
    refuse(checked_mapping,rows,original,original+new[:-1]); count+=1
    refuse(checked_mapping,rows,original,original+new+[new[0]]); count+=1
    p,role,window=new[0]; refuse(checked_mapping,rows,original,original+[(p+2,role,window)]+new[1:]); count+=1
    refuse(checked_mapping,rows,original,original+[(p,role,(window[1],window[0]))]+new[1:]); count+=1
    # Existing genuine printed literals and old header matches must stay distinct.
    for old_role in ('literal_inside_printed_page', 'running_header_boundary'):
        old_candidate = next(x for x in original if x[1] == old_role and x[2] is not None
                             and any(r['window'] == x[2] for r in rows))
        refuse(checked_mapping, rows, original, original+new+[old_candidate]); count+=1
    return count


def replay(pdf, corpus):
    # Re-run old full pin/corpus/roster/mapping guard before the supplement.
    historical = base.replay(pdf,corpus)
    rows = base.corpus_rows(corpus)
    original = base.printed_candidates(pdf)
    pages = page_lines(pdf)
    extra = [pair(page,pages[page-1],pages[page]) for page in SPECS]
    geometry_rows = {page:bbox_rows(pdf,page) for page in SPECS}
    geometries = {page:geometry(page,g) for page,g in geometry_rows.items()}
    changes, remaining = checked_mapping(rows,original,original+extra)
    cases = []
    for key,row in changes.items():
        even=EXPECTED[key]-1
        cases.append({'occurrence':row, 'preceding_physical_page':even,
                      'following_physical_page':even+1,
                      'separate_note_block_layout_sha256':SPECS[even][3],
                      'page_bottom_geometry':geometries[even]})
    tested=controls(pages,geometry_rows,rows,original,extra)
    return {'scope':'Five independently bounded source-layout roles; no text deletion, scanner change, legal classification or IR promotion',
            'source_pdf_sha256':historical['source_pdf_sha256'],
            'corpus_revision':historical['corpus_revision'], 'corpus_act_tree':historical['corpus_act_tree'],
            'historical_mapping_fingerprint':historical['mapping_fingerprint'],
            'historical_literal_roster':65, 'historical_header_matches':45, 'historical_body_matches':2,
            'historical_unresolved':18, 'supplemental_two_sided_matches':len(cases),
            'remaining_held_by_supplement':len(remaining), 'supplemental_cases':cases,
            'remaining_held_identities':[{'file':f,'line':l,'codepoint_start':c} for f,l,c in remaining],
            'semantic_negative_controls_rejected':tested}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pdf',required=True,type=Path)
    p.add_argument('--corpus',required=True,type=Path)
    a=p.parse_args()
    try:
        result=replay(a.pdf.read_bytes(),a.corpus)
    except (ValueError,OSError,KeyError,TypeError,IndexError,ET.ParseError,subprocess.SubprocessError) as exc:
        print(f'Act 613 footnote-boundary replay refused: {exc}',file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
