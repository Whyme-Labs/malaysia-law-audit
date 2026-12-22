#!/usr/bin/env python3
"""Verify the dated Act 638 Malay reprint and four frozen corpus records."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PDF_SHA = "cdf5707318cb5aec8833ad0168b10c2cbaa02c013ac1c1a5b181e33a798f7d34"
CORPUS = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
ACT = "acts/2004/638-national-anti-drugs-agency"
AMENDMENT = "acts/2016/a1514-national-anti-drugs-agency-amendment"
PINS = {
    ACT + "/README.md": "1135ff89bdba11abeafbbb8e8f5676885ca2e5f3",
    ACT + "/s-001.md": "f8a4f9acac67ddfdb45b2728331c3c48425792ba",
    AMENDMENT + "/s-002.md": "36dd6f83b437dd248c4637a22a1dd7714a6c6649",
    AMENDMENT + "/s-003.md": "c46343d48f3389dac576bd28abcd50b2b3cad13b",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def file_bytes(path):
    need(path.is_file(), f"expected a regular file: {path}")
    return path.read_bytes()


def flat(text):
    return " ".join(text.casefold().split())


def replay(pdf, corpus):
    raw = file_bytes(pdf)
    need(hashlib.sha256(raw).hexdigest() == PDF_SHA and raw.startswith(b"%PDF-"),
         "Act 638 Malay reprint: PDF identity mismatch")
    result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True, timeout=30)
    pages = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 17, "Act 638 Malay reprint: expected 17 physical pages")
    p1, p2, p5, p16, p17 = (flat(pages[n - 1]) for n in (1, 2, 5, 16, 17))

    need("akta 638" in p1 and "sebagaimana pada 15 oktober 2016" in p1,
         "p1: cover identity or edition date mismatch")
    need(re.search(r"kali terakhir dipinda melalui[^\d]*18 ogos 2016 akta a1514 yang mula berkuat kuasa pada", p2),
         "p2: latest amendment date mismatch")
    need(re.search(r"\[1 ogos 2007, p\.u\.\s*\(b\)\s*287/2007;\s*"
                   r"kecuali perenggan 6\(a\),\s*\(c\) dan \(d\)\]", p5),
         "p5: qualified appointment note mismatch")
    need("tajuk ringkas dan permulaan kuat kuasa" in p5 and
         "menteri boleh menetapkan tarikh yang berlainan" in p5,
         "p5: section 1 boundary or appointment clause mismatch")
    need(re.search(r"senarai pindaan.*?akta a1514.*?18-08-2016", p16),
         "p16: amendment table identity or date mismatch")
    rows = re.findall(r"^\s*(\d+)\s+Akta A1514\s+(\d{2}-\d{2}-\d{4})\s*$",
                      pages[16], flags=re.IGNORECASE | re.MULTILINE)
    need("senarai seksyen yang dipinda" in p17 and rows == [("2", "18-08-2016"), ("7", "18-08-2016")],
         "p17: exact section rows for A1514 do not match")

    corpus_text = {}
    for path, expected in PINS.items():
        data = file_bytes(corpus / path)
        blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        need(hashlib.sha1(blob).hexdigest() == expected, f"corpus blob mismatch: {path}")
        corpus_text[path] = flat(data.decode("utf-8"))
    meta = corpus_text[ACT + "/README.md"]
    need("as at 2016-10-15" in meta and "belum berkuat kuasa" in meta and
         "in force: 2016-08-18" in meta and "latest amendment" in meta,
         "corpus README: date/status labels mismatch")
    s1 = corpus_text[ACT + "/s-001.md"]
    need("minister by notification in the gazette" in s1 and
         "different dates for the coming into operation of different provisions" in s1,
         "corpus s1: scope mismatch")
    need("principal act” in this act, is amended in section 2" in corpus_text[AMENDMENT + "/s-002.md"] and
         "section 7 of the principal act is amended" in corpus_text[AMENDMENT + "/s-003.md"],
         "corpus A1514: principal section anchors mismatch")

    return {
        "source_role": "Ministry of Home Affairs-hosted Malay updated text",
        "pdf_sha256": PDF_SHA, "physical_pages": len(pages),
        "edition": {"as_at": "2016-10-15", "page": 1},
        "historical_appointment_note": {
            "date": "2007-08-01", "identifier": "P.U. (B) 287/2007",
            "except_paragraphs": ["6(a)", "6(c)", "6(d)"], "page": 5,
        },
        "latest_amendment": {
            "act": "A1514", "date": "2016-08-18", "principal_sections": ["2", "7"], "pages": [2, 16, 17],
        },
        "corpus_metadata": {"title_marker": "Belum Berkuat Kuasa", "in_force_label_date": "2016-08-18"},
        "corpus_reference_revision": CORPUS, "checked_corpus_blobs": PINS,
        "scope": "Dated page and blob provenance only; no original Gazette or current-law finding",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = replay(args.pdf, args.corpus)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
