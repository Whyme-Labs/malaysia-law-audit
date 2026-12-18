"""Check the Act 641 s35 marker and references in one pinned official PDF."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PIN = "8420503f0c71690b0f28bf48abd3a6bc3a865600bee8d7064881fbfb75f9a6a1"
PAGE = 27


def check_layout(text):
    if not re.search(r"(?m)^[ \t]*Chemical Weapons Convention[ \t]+27$", text):
        raise ValueError("printed page mismatch")
    section = re.search(r"(?ms)^35\. \(1\)\u2002(.*?)^36\. \(1\)", text)
    if section is None:
        raise ValueError("s35 section boundaries not found")
    # Count numeric opening markers independently of the following separator.
    starts = re.findall(r"(?m)^[ \t]*\(([0-9]+)\)([^\n]*)$", section[1])
    labels = [1, *(int(number) for number, _ in starts)]
    if labels != [1, 2, 3, 4]:
        raise ValueError("s35 physical opening labels mismatch")
    opening_4 = starts[-1][1]
    if not opening_4.startswith("\u2002"):
        raise ValueError("s35(4) extracted separator is not U+2002")
    opening_reference = r"^\u2002.*?\bsubsection \(1\), \(2\) or \(3\)$"
    if not re.fullmatch(opening_reference, opening_4):
        raise ValueError("s35(4) opening reference list mismatch")
    return labels


def check_pdf(raw):
    if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("PDF signature or SHA-256 mismatch")
    text = subprocess.run(
        ["pdftotext", "-layout", "-f", str(PAGE), "-l", str(PAGE), "-", "-"],
        input=raw, stdout=subprocess.PIPE, check=True,
    ).stdout.decode("utf-8")
    return {"byte_count": len(raw), "pdf_page": PAGE, "printed_page": PAGE,
            "sha256": PIN, "physical_labels": check_layout(text),
            "s35_4_extracted_separator": "U+2002",
            "scope": "one official Act 641 PDF text extraction only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    try:
        report = check_pdf(args.pdf.read_bytes())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
