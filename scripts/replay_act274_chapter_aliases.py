#!/usr/bin/env python3
"""Replay four frozen Act 274 tokens through two separate chapter aliases."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PDF = "770f3d09d07a5da00f3b454af82ce798d318eabc57bef6c6430446f2f6d9a994"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
RESEARCH = "bf10017a6b98b84c2708bbd3215545d15e75d59b"
ROOT = "acts/1982/274-finance-no-2"
SPANS = "1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd"
CONTEXT = "ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a"
PINS = {
    2: ("1092ec64e7db16158943274aed1860bce958b2523a83dd8195c1660f047a9b61",
        "9bcd7861cabc4e57f511431c77984162cf91edb8"),
    27: ("f7cee10ee7f1183c94889ee81c2b7ac4f2c60c772075ff5d90de1fb4d3f9ce60",
         "2b93b2a762a646b0c9cb7d5e2e7936e0b0562380"),
    30: ("e8d56bf8558c5849392ffe544c521f67c73afac225c0865c3c9eabdb7cec9183",
         "65a935a79fc58f27b6fd7674dbf8c20e9c2fb24c"),
    34: ("ba23f095ec8d68e2fdcc1af3569b45a46c6e3f4bde803f9a74ce80b0119f3938",
         "a04a0bea078aa670bd75eb48f91a99652f237e66"),
    35: ("9bff7b64db27f986ffded5543e03076759e1b94b90424342101d4c8d2d122ee5",
         "35f7557add4eb64a373be6d3cdf573424fb4f463"),
}
# Chapter, ordinance, opening page, declaration section/page, schedule section/page,
# next chapter/page, and (frozen corpus line, reference page, literal) for its two tokens.
CASES = (
    ("V", "Sabah", 21, 27, 21, 30, 22, "VI", 28, ((61, 24, "5A"), (85, 24, "20A"))),
    ("VI", "Sarawak", 28, 34, 29, 35, 29, "VII", 36, ((59, 31, "3A"), (83, 32, "20A"))),
)


def need(good, reason):
    if not good:
        raise ValueError(reason)


def pinned(path, digest, label, blob=None):
    need(path.is_file(), f"{label}: regular file required")
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, f"{label}: SHA-256 mismatch")
    if blob:
        need(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blob,
             f"{label}: Git blob mismatch")
    return data


def pages_of(pdf, numbers=None):
    result = {}
    for n in numbers or BASE_PAGES:
        data = subprocess.run(
            ["pdftotext", "-layout", "-f", str(n), "-l", str(n), "-", "-"],
            input=pdf, capture_output=True, check=True, timeout=15,
        ).stdout.decode()
        leaves = data.split("\f")
        need(len(leaves) == 2 and not leaves[-1].strip(), "physical page boundary missing")
        result[n] = [l for l in leaves[0].splitlines() if l.strip()]
    return result


def normalize(lines):
    return " ".join(" ".join(lines).split())


def anchor(lines, pattern):
    indices = [i for i, line in enumerate(lines) if re.search(pattern, line.strip())]
    need(len(indices) == 1, f"missing or ambiguous print anchor: {pattern}")
    return indices[0]


def cross_chapter_global(pages, corpus):
    p = pages[7]
    heading = anchor(p, r"^Amendment of Acts and Ordinances$")
    intro = anchor(p, r"^2\. The Income Tax Act 1967,")
    note = anchor(p, r"^\*NOTE—")
    need(heading < intro < note, "s2 physical anchors out of order")
    s2 = normalize(p[intro:note])
    need(s2 == normalize([corpus[2][2]])
         and re.search(r"Stamp Ordinance \(Sabah\), the Stamp Ordinance \(Sarawak\) and "
                       r"the Sales Tax Act 1972.*Chapters II, III, IV, V, VI and VII respectively\.$", s2),
         "s2 ordered source mapping mismatch")


def chapter_context(pages, corpus, profile):
    chapter, area, op, dec, dp, schedule, sp, following, fp, tokens = profile
    seq = (op, dp, sp, *(page for _, page, _ in tokens), fp)
    need(seq == tuple(sorted(seq)) and seq[-2] < fp, "selected print pages cross chapter boundary")
    start = anchor(pages[op], rf"^CHAPTER {chapter}$")
    heading = anchor(pages[op], rf"^AMENDMENTS TO THE STAMP ORDINANCE \({area.upper()}\)$")
    anchor(pages[fp], rf"^CHAPTER {following}$")
    need(start < heading, "ordered chapter heading not found")
    p = pages[dp]
    dec_line = anchor(p, rf"^{dec}\. The Stamp Ordinance \({area}\),")
    need(dp != op or heading < dec_line, "alias declaration precedes governing chapter")
    end = next((i for i in range(dec_line, len(p)) if p[i].strip().endswith(":")), None)
    need(end is not None, "alias declaration end missing")
    declaration = normalize(p[dec_line:end + 1])
    need(declaration == normalize([corpus[dec][2]]) and "“the Ordinance”" in declaration,
         "chapter-local ordinance designation differs from corpus")
    b = pages[sp]
    h = anchor(b, r"^Amendment of First Schedule$")
    n = anchor(b, rf"^{schedule}\.\s+The First Schedule to the Ordinance is amended—$")
    need(h < n and normalize([b[n]]) == normalize([corpus[schedule][2]])
         and (sp != dp or end < h), "bounded First Schedule root mismatch")
    return [
        {"printed_chapter": chapter, "printed_ordinance_title": f"Stamp Ordinance ({area})",
         "chapter_open_physical_page": op, "chapter_local_declaration_section": dec,
         "chapter_local_declaration_physical_page": dp, "amending_section": schedule,
         "amending_section_root_physical_page": sp},
        tokens,
    ]


def selected_marker(page, raw, token):
    if token != "20A":
        item = anchor(page, r"^new sub sub-item 27\(a\)\(ii\):$")
        match = anchor(page, rf"^“\(ii\) Being instruments under section {token}—$")
        need(match == item + 1 and raw.startswith(page[match].strip()), "quoted item 27 reference mismatch")
        return "quoted_item_27"
    witness = anchor(page, r"^section 20A:?\s{2,}section$")
    start = anchor(page, r"^“\(a\) In the case specified in\s{2,}See that$")
    intro = anchor(page, r"^of the property of greater value\.” in item 43 the following:$")
    ending = anchor(page, r"^\(b\) In any other case\s*:")
    need(intro + 1 == start and start + 1 == witness and witness + 1 == ending
         and normalize(page[start:witness + 1]) == normalize([raw]), "quoted item 43 reference mismatch")
    return "quoted_item_43"


def frozen_rows(spans, context):
    for data, version in ((spans, "v0.29"), (context, "v0.30")):
        need(
            data["version"] == version and data["corpus_revision"] == CORPUS
            and data["research_revision"] == RESEARCH,
            "frozen report revision mismatch",
        )
    need(context["span_report_sha256"] == SPANS, "frozen context-to-spans linkage mismatch")
    report = [r for r in context["results"] if r["source"].startswith(ROOT + "/")
              and r["kind"] == "missing_from_snapshot" and r["queue"] == "deferred"]
    by_id = {r["occurrence_id"]: r for r in report}
    selected = [r for r in spans["occurrences"] if r["occurrence_id"] in by_id]
    need(len(report) == len(by_id) == len(selected) == 15
         and len({r["occurrence_id"] for r in selected}) == 15, "Act 274 frozen queue size mismatch")
    return selected, by_id


def replay(pages, corpus, spans, context):
    p1 = pages[1]
    need(anchor(p1, r"^Act 274$") < anchor(p1, r"^FINANCE \(NO\. 2\) ACT 1982$")
         < anchor(p1, r"^Incorporating all amendments up to 1 January 2006$"),
         "cover identity or edition mismatch")
    cross_chapter_global(pages, corpus)
    frozen, by_id = frozen_rows(spans, context)
    records = []
    for case in CASES:
        meta, tokens = chapter_context(pages, corpus, case)
        n = meta["amending_section"]
        seen = []
        path = f"{ROOT}/s-{n:03d}.md"
        for line, phys, token in tokens:
            raw = corpus[n][line - 1]
            item = selected_marker(pages[phys], raw, token)
            matches = [r for r in frozen if r["source"] == path and r["line"] == line and r["target"] == token]
            need(len(matches) == 1, "frozen selected source identity ambiguous")
            r = matches[0]
            old = by_id[r["occurrence_id"]]
            lo, hi = r["token_span_codepoints"]
            b_lo, b_hi = r["token_span_utf8_bytes"]
            need(r["source_blob"] == old["source_blob"] == PINS[n][1]
                 and r["source_sha256"] == PINS[n][0] and old["target"] == token and old["source"] == path
                 and old["line"] == line and old["token_span_codepoints"] == [lo, hi]
                 and r["kind"] == "missing_from_snapshot"
                 and old["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
                 and not old["ir_eligible"] and not r["ir_eligible"],
                 "frozen token clone or provenance mismatch")
            need(raw[lo:hi].upper() == raw.encode()[b_lo:b_hi].decode().upper() == token,
                 "frozen token span mismatch")
            seen.append({"occurrence_id": r["occurrence_id"], "literal": token, "corpus_line": line,
                         "quoted_schedule_item": item, "physical_page": phys, "span_codepoints": [lo, hi],
                         "span_utf8_bytes": [b_lo, b_hi]})
        records.append({**meta, "corpus_path": path, "corpus_blob": PINS[n][1], "tokens": seen})
    need(len({t["occurrence_id"] for r in records for t in r["tokens"]}) == 4,
         "selected four source IDs must remain distinct")
    return {
        "scope": "Printed chapter and alias identity only; no target verification, disposition, or legal effect",
        "source_pdf_sha256": PDF, "corpus_revision": CORPUS, "research_revision": RESEARCH,
        "s2_ordered_mapping_physical_page": 7, "act274_historical_deferred_queue_size": 15,
        "frozen_occurrences_checked": 4, "chapters": records,
    }



EXTENDED_PINS = {
    4: ("7502006c03fee78081851a9ff59e511f79c01db6a73c6435b7e692a755061642",
        "d86d231134229fcf214142ae8767e189e9b331f1"),
    5: ("c583c6f6289dd4683a0ec52c93bc9da06f43e97ebdbc0b30ef26ca9918354849",
        "7075d106435d1867584cb0d0fdfc93e6acd724be"),
    7: ("d1ded176741b82014f0931137126140403576afed56b5510eebb67e79ded6a34",
        "76855a79dc9d8a008a19cc24801291cb6c23a0f2"),
    11: ("ca0e3d43a75c393e0977afad00eb191af36e366f62ea12a527906416e232620a",
         "bd0555f4425e4539d41b70c9117af0aabc63f81d"),
    14: ("2b31072214f1f924a841adbf83c3163ead6a02a9e46b310b73c177439be9602c",
         "9b8d899a22344d28f006e2a15349f36915d64f6c"),
    21: ("0b28622b12afcb68a575bc413cb66eb80b7dda87ea198c637cd614e8cbf29acf",
         "da35f7aa16ac22e6668a96c30a4d4567be110d15"),
    22: ("95f7a7e24747db624f0e458f5a8a24ec7f34c25bc04d54a0a55468bd7bebfc6c",
         "dadf99170256d554df5fdf1b314115e3f5a200d1"),
    29: ("921cc2d23fab941177ad77b937336b09c5d218d3c77e6401758f9a691b0097aa",
         "31002612c6f750c435c585602bd48a0248c33804"),
    38: ("e8c69154eac38fe276f450e18a766c407c50902f8049c0f0cd2d72ba0904eb6e",
         "6daa66247ddb91fdb926d95e145fc85dfb5f26c0"),
    39: ("13af4678828df612e389ef2f3316de8cd7e6fffdfaa5d810b6374b2f8d8d0cb3",
         "776521fd5b453bb80342ed06caabcf0c1fdad6d4"),
}
ALL_PINS = {**PINS, **EXTENDED_PINS}
BASE_PAGES = (1, 7, 21, 22, 24, 28, 29, 31, 32, 36)
MORE_PAGES = (8, 9, 10, 12, 13, 14, 15)
# Selected chapter's opener and next opener, exact printed local designation and declaration.
CHAPTERS = {
    "II": ("Income Tax Act 1967", "the principal Act", 8, "III", 13, 4, 8),
    "IV": ("Stamp Ordinance 1949", "the Ordinance", 14, "V", 21, 21, 14),
    "V": ("Stamp Ordinance (Sabah)", "the Ordinance", 21, "VI", 28, 27, 21),
    "VI": ("Stamp Ordinance (Sarawak)", "the Ordinance", 28, "VII", 36, 34, 29),
    "VII": ("Sales Tax Act 1972", "the principal Act", 36, None, None, 38, 36),
}
INSERTIONS = {5: ("II", 8), 11: ("II", 10), 22: ("IV", 15),
              27: ("V", 21), 29: ("V", 21), 34: ("VI", 29), 39: ("VII", 36)}
INSERTION = re.compile(
    r" is amended by inserting immediately after section (?P<after>\d+[A-Z]?) "
    r"the following new sections? (?P<first>\d+[A-Z]?)(?: and (?P<second>\d+[A-Z]?))?:$"
)


def exact_through(lines, first, end_text):
    end = next((i for i in range(first, len(lines)) if lines[i].strip().endswith(end_text)), None)
    need(end is not None, "expected physical terminal boundary absent")
    return normalize(lines[first:end + 1]), end


def control(pages, corpus, chapter):
    title, alias, opener, next_id, next_page, declare, dp = CHAPTERS[chapter]
    a = anchor(pages[opener], rf"^CHAPTER {chapter}$")
    h = anchor(pages[opener], rf"^AMENDMENTS TO THE {re.escape(title.upper())}$")
    d = anchor(pages[dp], rf"^{declare}\. ")
    need(a < h and opener <= dp and (dp != opener or h < d), "chapter/declaration boundary mismatch")
    if next_id is not None:
        anchor(pages[next_page], rf"^CHAPTER {next_id}$")
    end_text = ":" if declare in {27, 34} else "."
    command, end = exact_through(pages[dp], d, end_text)
    need(command == normalize([corpus[declare][2]]) and title in command
         and f"“{alias}”" in command and "in this Chapter" in command,
         "chapter-local alias differs from its pinned declaration")
    return {"chapter": chapter, "printed_title": title, "printed_alias": alias,
            "chapter_open_page": opener, "next_chapter_open_page": next_page,
            "declaration_section": declare, "declaration_page": dp,
            "declaration_end_offset": end}


def inside(chapter, section, page, root):
    next_page = chapter["next_chapter_open_page"]
    dp = chapter["declaration_page"]
    need(page >= dp and (next_page is None or page < next_page)
         and (page != dp or section == chapter["declaration_section"]
              or root > chapter["declaration_end_offset"]), "source role outside declared chapter")


def verify_token(frozen, by_id, section, line, token, raw):
    path = f"{ROOT}/s-{section:03d}.md"
    matches = [r for r in frozen if r["source"] == path and r["line"] == line and r["target"] == token]
    need(len(matches) == 1, "frozen selected role missing or ambiguous")
    r = matches[0]
    old = by_id[r["occurrence_id"]]
    lo, hi = r["token_span_codepoints"]
    a, b = r["token_span_utf8_bytes"]
    digest, blob = ALL_PINS[section]
    need(r["source_blob"] == old["source_blob"] == blob and r["source_sha256"] == digest
         and old["source"] == path and old["line"] == line and old["target"] == token
         and old["token_span_codepoints"] == [lo, hi]
         and r["kind"] == "missing_from_snapshot"
         and old["automatic"] == {"status": "deferred", "reason": "principal_chapter_unconfirmed"}
         and not old["ir_eligible"] and not r["ir_eligible"],
         "frozen source and lexical role pins mismatch")
    need(raw[lo:hi].upper() == raw.encode()[a:b].decode().upper() == token, "token span mismatch")
    return {"occurrence_id": r["occurrence_id"], "literal": token, "corpus_line": line,
            "corpus_path": path, "corpus_blob": blob, "span_codepoints": [lo, hi], "span_utf8_bytes": [a, b]}


def inserted_tokens(pages, corpus, frozen, by_id, controls):
    records = []
    for section, (chapter, page) in INSERTIONS.items():
        leaf = pages[page]
        start = anchor(leaf, rf"^{section}\. ")
        inside(controls[chapter], section, page, start)
        command, end = exact_through(leaf, start, ":")
        raw = corpus[section][2]
        alias = controls[chapter]["printed_alias"]
        need(command == normalize([raw]) and (section == controls[chapter]["declaration_section"]
             or command.startswith(f"{section}. {alias[0].upper() + alias[1:]} ")), "wrong printed insertion command")
        match = INSERTION.search(raw)
        need(match is not None, "positional predecessor/new-label grammar mismatch")
        names = {g: match[g] for g in ("first", "second") if match[g] is not None}
        for label in names.values():
            need(anchor(leaf, rf"^{re.escape(label)}\s*\.\s+") > end,
                 "new-label root not printed inside insertion after command")
        for word in (r for r in frozen if r["source"] == f"{ROOT}/s-{section:03d}.md"):
            role = {
                match.span(group): "new_section_label_operand" for group in names
            }
            role[match.span("after")] = "positional_predecessor_operand"
            selected = role.get(tuple(word["token_span_codepoints"]))
            need(selected is not None, "frozen token not at a verified command operand")
            t = verify_token(frozen, by_id, section, 3, word["target"], raw)
            records.append({**t, "printed_role": selected, "printed_chapter": chapter,
                            "amending_section": section, "physical_page": page})
    return records


def quoted_references(pages, corpus, frozen, by_id, chapter):
    p9, p12 = pages[9], pages[12]
    s7 = anchor(p9, r"^7\.\s+Subsection 39\(1\) of the principal Act is amended—$")
    c = anchor(p9, r"^\(c\) by inserting immediately after paragraph \(h\)")
    p_i = anchor(p9, r"^“\(i\) any contract payment")
    following = anchor(p9, r"^Amendment of section 67$")
    need(s7 < c < p_i < following, "s7 inserted paragraph scope mismatch")
    s14 = anchor(p12, r"^14\. Schedule 3 to the principal Act is amended by inserting$")
    p37b = anchor(p12, r"^37B\. The provisions of this Schedule")
    title = anchor(p12, r"^“Qualifying expenditure:")
    need(s14 < title < p37b and p12[-1].strip().endswith("research.”."),
         "s14 inserted paragraph scope mismatch")
    inside(chapter, 7, 9, s7)
    inside(chapter, 14, 12, s14)
    rows = ((7, 11, 9, "107A", p9[c:following]), (14, 9, 12, "34A", p12[p37b:]))
    out = []
    for section, line, page, token, quoted in rows:
        raw = corpus[section][line - 1]
        need(normalize(quoted) == normalize([raw]) and f"section {token}" in raw,
             "printed inserted-text reference differs from corpus")
        t = verify_token(frozen, by_id, section, line, token, raw)
        out.append({**t, "printed_role": "quoted_inserted_text_reference", "printed_chapter": "II",
                    "amending_section": section, "physical_page": page})
    return out


def replay_all(pages, corpus, spans, context):
    old = replay(pages, corpus, spans, context)
    frozen, by_id = frozen_rows(spans, context)
    controls = {c: control(pages, corpus, c) for c in CHAPTERS}
    records = inserted_tokens(pages, corpus, frozen, by_id, controls)
    records.extend(quoted_references(pages, corpus, frozen, by_id, controls["II"]))
    need(len(records) == 11, "remaining Act 274 printed roles not conserved")
    for ch in old["chapters"]:
        for t in ch["tokens"]:
            records.append({
                **t, "printed_role": "quoted_schedule_item_reference",
                "printed_chapter": ch["printed_chapter"], "amending_section": ch["amending_section"],
                "corpus_path": ch["corpus_path"], "corpus_blob": ch["corpus_blob"],
            })
    ids = {r["occurrence_id"] for r in records}
    need(len(ids) == len(records) == 15 and ids == set(by_id), "printed role witness did not conserve frozen IDs")
    roles = {k: sum(r["printed_role"] == k for r in records) for k in {r["printed_role"] for r in records}}
    need(roles == {"new_section_label_operand": 8, "positional_predecessor_operand": 1,
                  "quoted_inserted_text_reference": 2, "quoted_schedule_item_reference": 4},
         "Act 274 expected source-role totals mismatch")
    return {**{k: v for k, v in old.items() if k not in {"frozen_occurrences_checked", "chapters"}},
            "scope": "Printed scope and lexical operand provenance; no target verification, disposition, or legal effect",
            "frozen_occurrences_checked": 15, "printed_role_totals": roles,
            "chapter_controls": [
                {k: v for k, v in x.items() if k != "declaration_end_offset"} for x in controls.values()
            ],
            "occurrences": sorted(records, key=lambda r: (r["amending_section"], r["corpus_line"], r["span_codepoints"]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agc-pdf", type=Path, required=True)
    parser.add_argument("--corpus-slices", type=Path, required=True)
    parser.add_argument("--spans", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--all-frozen-occurrences", action="store_true")
    args = parser.parse_args()
    try:
        pdf = pinned(args.agc_pdf, PDF, "AGC PDF")
        corpus = {
            n: pinned(args.corpus_slices / f"s-{n:03d}.md", digest, f"corpus s{n}", blob)
            .decode("utf-8-sig").splitlines()
            for n, (digest, blob) in (ALL_PINS if args.all_frozen_occurrences else PINS).items()
        }
        check = replay_all if args.all_frozen_occurrences else replay
        page_numbers = sorted(BASE_PAGES + MORE_PAGES) if args.all_frozen_occurrences else BASE_PAGES
        receipt = check(pages_of(pdf, page_numbers), corpus,
                         json.loads(pinned(args.spans, SPANS, "frozen spans")),
                         json.loads(pinned(args.context, CONTEXT, "frozen context")))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Act 274 chapter replay refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
