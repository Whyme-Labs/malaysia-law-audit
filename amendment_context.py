"""Conservative extraction and commencement gates; no legal applicability inference."""
from __future__ import annotations
import hashlib, json, re
from datetime import date
from pathlib import Path

CONTAINER = re.compile(r'^#\s*Section\s+\d+[a-z]*\.\s*New\s+(Part|Chapter|Division)\s+([\da-z]+)(?:\s+of\s+Part\s+([\da-z]+))?\s*$', re.I)
INTRO = re.compile(r'\bis amended\b[^\n]{0,500}?\bby inserting\b[^\n]{0,300}?\bthe following\s+(part|chapter|division)\s*:\s*“', re.I)
SECTION = re.compile(r'^\s*(\d+)([a-z]*)\.\s+\S', re.I)
ILLUSTRATION = re.compile(r'^\s*(?:ILLUSTRATIONS?|EXAMPLES?)\b', re.I)
TERRITORIAL = re.compile(r'\badopted\b.{0,180}\bLegislature\b.{0,80}\bState\b|\bcomes? into operation in the Federal Territories\b', re.I | re.S)
PHASED = re.compile(r'\bdifferent dates\b.{0,160}\bdifferent provisions\b', re.I | re.S)


def suffix_value(s):
    v = 0
    for c in s.upper():
        v = v * 26 + ord(c) - ord('A') + 1
    return v


def nested_ops(text):
    """Return (section IDs and line numbers, reason). Nonmatching headings are not candidates.

    One explicitly introduced, balanced, quoted container. Require adjacent IDs;
    reject illustrations and ambiguous numbering. Unsupported cases stay visible.
    """
    first = text.split('\n', 1)[0].strip()
    heading = CONTAINER.fullmatch(first)
    if not heading:
        return [], None
    intro = INTRO.search(text)
    if not intro or intro[1].lower() != heading[1].lower():
        return [], 'unsupported_container_preamble'
    if heading[3] and (heading[1].lower() != 'division' or not re.search(r'\bin\s+Part\s+'+re.escape(heading[3])+r'\b', intro[0], re.I)):
        return [], 'container_parent_mismatch'
    start = intro.end()
    payload = text[start:]
    header = re.match(r'\s*(Part|Chapter|Division)\s+([\da-z]+)\b', payload, re.I)
    if not header or (header[1].lower(), header[2].lower()) != (heading[1].lower(), heading[2].lower()):
        return [], 'container_header_mismatch'
    depth = 1
    end = None
    for i, c in enumerate(payload):
        if c == '“': depth += 1
        elif c == '”': depth -= 1
        if depth == 0:
            end = i
            break
    if end is None or payload[end+1:].strip() not in ('', '.', ';'):
        return [], 'ambiguous_container_quote_boundary'
    body = payload[:end]
    offset = text.count('\n', 0, start) + 1
    depth = 1
    found = []
    previous = None
    for i, line in enumerate(body.splitlines()):
        if depth == 1:
            if ILLUSTRATION.match(line):
                return [], 'illustration_requires_review'
            m = SECTION.match(line)
            if m:
                n, s = int(m[1]), m[2].upper()
                cur = (n, suffix_value(s))
                if previous and not ((cur[0] == previous[0] and cur[1] == previous[1]+1) or (cur[0] == previous[0]+1 and cur[1] == 0)):
                    return [], 'non_adjacent_or_duplicate_section_labels'
                found.append((str(n)+s, offset+i))
                previous = cur
        depth += line.count('“') - line.count('”')
    return (found, None) if found else ([], 'no_section_labels')


def blob_sha(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def load_registry():
    return json.loads(Path(__file__).with_name('commencement_registry.json').read_text(encoding='utf-8'))


def resolve_commencement(act, section, metadata_date, as_of, jurisdiction, commencement_raw, registry):
    """Resolve commencement evidence, not the legal scope or applicability of the Act.

    Exact jurisdiction rules only; absence of a rule is unknown. A verified
    commencement date never authorizes comparison to an unqualified regional base.
    """
    act = act.upper()
    section = str(section).upper()
    when = date.fromisoformat(as_of)
    jurisdiction = jurisdiction.lower() if jurisdiction else None
    clause = commencement_raw.decode('utf-8-sig', errors='replace') if commencement_raw else ''
    profile = registry.get(act)
    mode = profile['mode'] if profile else 'territorial' if TERRITORIAL.search(clause) else 'phased' if PHASED.search(clause) else 'metadata'
    evidence = {'mode':mode, 'jurisdiction':jurisdiction, 'amending_section':section, 'metadata_date':metadata_date, 'effective':None, 'status':'date_unknown', 'sources':[]}
    if profile:
        evidence['sources'] = profile['sources']
        if not commencement_raw or blob_sha(commencement_raw) != profile['commencement_blob_sha1']:
            evidence['status'] = 'registry_source_mismatch'
            return evidence
    if mode == 'metadata':
        evidence['effective'] = metadata_date
        evidence['status'] = 'metadata_date_only' if metadata_date else 'date_unknown'
        return evidence
    if mode == 'territorial' and not jurisdiction:
        evidence['status'] = 'jurisdiction_required'
        return evidence
    if not profile:
        evidence['status'] = 'jurisdiction_unverified' if mode == 'territorial' else 'section_schedule_unverified'
        return evidence
    matches = [r for r in profile['rules'] if (section in r['sections'] or r['sections'] == ['*']) and (jurisdiction in r['jurisdictions'] or mode == 'phased' and r['jurisdictions'] == ['*'])]
    if len(matches) != 1:
        evidence['status'] = 'overlapping_commencement_rules' if matches else 'jurisdiction_unverified' if mode == 'territorial' else 'section_schedule_unverified'
        return evidence
    rule = matches[0]
    evidence.update({'effective':rule['effective'], 'adoption':rule['adoption'], 'instrument':rule['instrument'], 'sources':rule['sources']})
    if rule['adoption'] == 'excluded':
        evidence['status'] = 'excluded_from_adoption'
    elif not rule['effective']:
        evidence['status'] = 'date_unknown'
    elif when < date.fromisoformat(rule['effective']):
        evidence['status'] = 'not_yet_effective'
    elif rule['adoption'] == 'partial':
        evidence['status'] = 'partial_adoption_review'
    elif rule['adoption'] != 'full':
        evidence['status'] = 'adoption_unverified'
    else:
        evidence['status'] = 'effective'
    return evidence


def gate_status(evidence):
    if evidence['status'] in ('metadata_date_only', 'effective'):
        return 'regional_snapshot_required' if evidence['mode'] == 'territorial' else None
    return evidence['status']
