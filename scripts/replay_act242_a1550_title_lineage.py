"""Replay the pinned Act 242 reprint and selected A1550 corpus clauses."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PDF_SHA = "679998e6610b5cc6ce3027c7d247552ebc97f84780a87401b7146551aa28beb5"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
PINS = ("d12f5295cd8e72a19530253fffc6aee929da8f87", "0a776ca596e9aa39973958174254d5c887747fe9")
OLD = "valuers, appraisers and estate agents act 1981"
NEW = "valuers, appraisers, estate agents and property managers act 1981"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def norm(text):
    return " ".join(text.casefold().split())


def once(text, pattern, label):
    need(len(re.findall(pattern, norm(text))) == 1, label)


def pdf_pages(raw):
    need(raw.startswith(b"%PDF-") and len(raw) == 741914 and
         hashlib.sha256(raw).hexdigest() == PDF_SHA, "Act 242 reprint byte pin")
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                          input=raw, capture_output=True, check=True).stdout.decode("utf-8")
    pages = text.removesuffix("\f").split("\f")
    need(len(pages) == 71, "Act 242 reprint page count")
    return pages


def check_pdf(pages):
    old, new = map(re.escape, (OLD, NEW))
    once(pages[0], rf"act 242 {new} as at 1 august 2018\b", "reprint cover")
    once(pages[1], r"latest amendment made by act a1550 which came into operation on (?:…\s*)+2 january 2018\b",
         "publisher's A1550 date line")
    once(pages[6], rf"short title and application 1\. this act may be cited as the {new} and shall apply throughout malaysia\.",
         "section 1 short title")
    once(pages[6], rf"\* note—previously known as the {old}\. change in short title vide section 3 of the "
         r"valuers, appraisers and estate agents \(amendment\) act 2017 \[act a1550\] which comes into operation on "
         r"2 january 2018–see p\.u\. \(b\) 605/2017\.", "section 1 editorial annotation")


def check_corpus(raw, idx):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    need(blob == PINS[idx], f"A1550 s{idx + 2} corpus blob pin")
    lines = raw.decode("utf-8").splitlines()
    expected = [
        f"2. the {OLD} [act 242], which is referred to as the “principal act” in this act, is amended in "
        "the long title by substituting for the words “valuers, appraisers and estate agents” the words "
        "“valuers, appraisers, estate agents and property managers”.",
        f"3. section 1 of the principal act is amended by substituting for the words “{OLD}” the words “{NEW}”.",
    ]
    need([norm(line) for line in lines if line.strip() and not line.startswith("#")] == [expected[idx]],
         f"A1550 s{idx + 2} exact corpus clause")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reprint", required=True, type=Path)
    parser.add_argument("--a1550-s2", required=True, type=Path)
    parser.add_argument("--a1550-s3", required=True, type=Path)
    args = parser.parse_args()
    try:
        check_pdf(pdf_pages(args.reprint.read_bytes()))
        for i, path in enumerate((args.a1550_s2, args.a1550_s3)):
            check_corpus(path.read_bytes(), i)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"act242_reprint_sha256": PDF_SHA, "physical_pages": [1, 2, 7],
                      "selected_corpus_blob_pins": list(PINS), "corpus_revision_for_pins": REV,
                      "scope": "Dated reprint and two corpus blobs only; no original A1550 PDF, standalone notice, full corpus revision or legal effect verified."}, indent=2))


if __name__ == "__main__":
    main()
