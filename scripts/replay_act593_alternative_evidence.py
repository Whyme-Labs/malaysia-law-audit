#!/usr/bin/env python3
"""Replay the dated alternative-trigger evidence for inactive-01."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ACT = "acts/1927/593-criminal-procedure-code"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = {
    "code": "429b6ab4419326b9f43474bd72667de41113554eccb13f7c273d8bf6b44ffacd",
    "amendment": "e39cb68669475e6eb376e6b1020b06bf3a305cae3015e3cb844138b1f3caa776",
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def checked_bytes(path, role):
    data = path.read_bytes()
    need(data.startswith(b"%PDF-") and hashlib.sha256(data).hexdigest() == PINS[role],
         f"{role}: PDF signature or SHA-256 mismatch")
    return data


def run(argv, data):
    return subprocess.run(argv, input=data, capture_output=True, check=True).stdout


def code_pages(data):
    raw = run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"], data)
    pages = raw.decode("utf-8").removesuffix("\f").split("\f")
    need(len(pages) == 369, "unexpected Act 593 page count")
    return dict(enumerate(map(norm, pages), 1))


def amendment_pages(data):
    def page(n):
        img = run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "175",
                   "-singlefile", "-gray", "-"], data)
        return norm(run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
                        img).decode("utf-8"))
    return {n: page(n) for n in (2, 3, 4)}


def check_pages(c, a):
    need("act 593" in c[1] and "as at 4 july 2023" in c[1], "unexpected Code edition")
    need(re.search(r"157\.\s*\(deleted by act a1132\)", c[106])
         and re.search(r"158\.\s*\(1\) any court may alter or add", c[106]),
         "deleted s157 or separate s158 provision missing")
    need(re.search(r"159\.\s*if a charge.*?either section 157 or 158,", c[107]),
         "s159 alternative pair is not 157-or-158")
    need("27 september 2001" in a[2] and "tarikh diterbitkan dalam warta" in a[2]
         and "akta 593" in a[3] and "akta a1132" in a[3]
         and "tarikh yang berlainan bagi permulaan kuat kuasa" in a[3]
         and re.search(r"\b5\.\s*seksyen 157 akta ibu dipotong", a[4]),
         "A1132 publication, staging authority or s5 deletion locator missing")
    need(re.search(r"act a1132 criminal procedure code s\.\s*1,\s*3-8,\s*10\s*&\s*"
                   r"\(amendment\) act 2001 20: 01-08-2002;\s*"
                   r"s\.\s*2,\s*9,\s*11-19\s*&\s*21:\s*15-09-2012", c[350])
         and re.search(r"\b157 act a1132 01-08-2002\b", c[357]),
         "A1132 stages or s157 table date missing")


def check_corpus(corpus):
    reg = json.loads((ROOT / "formal/inactive-target-review.json").read_bytes())
    need(reg["corpus_revision"] == REV, "unexpected frozen corpus revision")
    hits = [r for r in reg["cases"] if r["review_id"] == "inactive-01"]
    need(len(hits) == 1, "expected one inactive-01 row")
    r = hits[0]
    p157, p158, p159 = [f"{ACT}/s-{n}.md" for n in (157, 158, 159)]
    need(r["instrument"] == ACT and r["source"] == p159 and r["line"] == 3
         and r["target"] == "157" and r["target_paths"] == [p157]
         and r["bucket"] == "residual_reference" and r["reason_code"] == "operative_trigger"
         and r["legal_status"] == "independent_review_pending" and r["ir_eligible"] is False,
         "historical row drift or unsupported promotion")
    for rel, sha in ((p157, r["target_blob"]), (p158, "429c196955dc5e78246e83d5dea44ae1fc660ef8"),
                     (p159, r["source_blob"])):
        raw = (corpus / rel).read_bytes()
        need(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == sha,
             f"pinned corpus bytes mismatch: {rel}")
        if rel == p159:
            need(hashlib.sha256(raw).hexdigest() == r["source_sha256"], "source SHA-256 mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("corpus", *PINS):
        p.add_argument("--" + arg, required=True, type=Path)
    args = p.parse_args()
    try:
        check_corpus(args.corpus)
        c = code_pages(checked_bytes(args.code, "code"))
        a = amendment_pages(checked_bytes(args.amendment, "amendment"))
        check_pages(c, a)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "review_id": "inactive-01", "corpus_revision": REV,
        "act593": {"edition": "2023-07-04", "source": "159", "source_page": 107,
                   "deleted_alternative": "157", "separate_alternative": "158", "targets_page": 106},
        "a1132": {"publication": "2001-09-27", "deletion_section": 5, "deletion_page": 4},
        "reprint_tables": {"deletion_stage": "2002-08-01", "other_stage": "2012-09-15",
                           "pages": [350, 357]},
        "bucket": "residual_reference", "legal_status": "independent_review_pending", "ir_eligible": False,
        "sha256": PINS, "scope": "Dated source evidence only; no appointment notice or legal effect verified",
    }, indent=2))


if __name__ == "__main__":
    main()
