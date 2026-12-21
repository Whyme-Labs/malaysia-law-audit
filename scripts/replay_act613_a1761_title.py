#!/usr/bin/env python3
"""Replay two printed title witnesses and separately pinned corpus metadata."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

AMENDMENT = (399957, 46, "917252f579831403ec8cc29cf2dd9398c8705bebd6edfe52c0b80285517743f3")
ACT613 = (1555177, 184, "71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda")
SECTION = "6f99aa3c6b9b313b10f924c0fef784d8b0023bb4"
METADATA = "87e24dbff44ac2085083ecf2eaab9ff376dbf68a"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
COMMAND = (
    '3. Subsection 1(1) of the principal Act is amended by inserting after '
    'the words “Anti-Terrorism Financing” the words “, Anti-Restricted Activity Financing”.'
)
TITLE = (
    "Anti-Money Laundering, Anti-Terrorism Financing, Anti-Restricted Activity "
    "Financing and Proceeds of Unlawful Activities Act 2001"
)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pdf(raw, pin, role):
    size, count, sha = pin
    need(raw.startswith(b"%PDF-") and len(raw) == size
         and hashlib.sha256(raw).hexdigest() == sha, f"{role}: PDF byte pin")
    text = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=raw, capture_output=True, check=True, timeout=30,
    ).stdout.decode("utf-8")
    pages = text.removesuffix("\f").split("\f")
    need(len(pages) == count, f"{role}: PDF page count")
    return [" ".join(page.split()) for page in pages]


def blob(raw, pin, role):
    header = ("blob %d\0" % len(raw)).encode("ascii")
    need(hashlib.sha1(header + raw).hexdigest() == pin, f"{role}: corpus blob pin")
    return raw.decode("utf-8").splitlines()


def check_pages(amendment, reprint):
    need("LAWS OF MALAYSIA Act A1761" in amendment[0], "A1761 cover identity")
    p4 = amendment[3]
    need(p4.count("Amendment of section 1") == 1
         and p4.count("Amendment of section 3") == 1, "A1761 p4 heading boundary")
    body = p4.split("Amendment of section 1", 1)[1].split("Amendment of section 3", 1)[0]
    need(body.strip() == COMMAND, "A1761 p4 exact s3 command")
    cover = reprint[0]
    need(f"Act 613 {TITLE.upper()} As at 1 March 2026" in cover
         and "NOT AN AUTHENTIC TEXT." in cover
         and "proceeeds" not in cover.casefold(), "Act 613 p1 printed title and edition")


def main():
    p = argparse.ArgumentParser(description="Compare exact A1761 and Act 613 title witnesses.")
    for role in ("amendment", "act613", "section", "metadata"):
        p.add_argument("--" + role, type=Path, required=True)
    a = p.parse_args()
    try:
        check_pages(pdf(a.amendment.read_bytes(), AMENDMENT, "amendment"),
                    pdf(a.act613.read_bytes(), ACT613, "act613"))
        section = blob(a.section.read_bytes(), SECTION, "section")
        meta = blob(a.metadata.read_bytes(), METADATA, "metadata")
        need(section.count(COMMAND) == 1, "corpus s3 insertion")
        need(meta[0] == "# " + TITLE.replace("Proceeds", "Proceeeds") + " [Act 613]",
             "corpus metadata spelling")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "pdf_sha256": {"amendment": AMENDMENT[2], "act613": ACT613[2]},
        "physical_pages": {"amendment": [1, 4], "act613": [1]},
        "corpus_revision_for_pins": REV,
        "corpus_blobs": {"section": SECTION, "metadata": METADATA},
        "scope": "Printed title and selected corpus metadata only. No legal effect or AGC-BNM byte equivalence asserted.",
    }, indent=2))


if __name__ == "__main__":
    main()
