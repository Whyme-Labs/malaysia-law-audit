"""Pinned SSM Act 777 s266 physical-label comparison; no legal interpretation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PINS = {
    "enacted_2016": ("7423c7e7af97860f2364d478afa59cbd6a6115fe89828420be777fad85c1b55e", 270, 272, ("1", "2", "3", "4", "5")),
    "updated_2025": ("c7026bcfa45fede144cf4e6b958e16980397c8f68a52bbbc7bac135710fb1124", 298, 300, ("1", "2", "2", "4", "5")),
}

def check(path, role):
    digest, first, last, labels = PINS[role]
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest or not raw.startswith(b"%PDF-"):
        raise ValueError(f"{role}: PDF signature or SHA-256 mismatch")
    pages = subprocess.run(
        ["pdftotext", "-f", str(first), "-l", str(last), "-", "-"],
        input=raw, stdout=subprocess.PIPE, check=True,
    ).stdout.decode("utf-8").split("\f")
    if len(pages) != 4 or pages[-1]:
        raise ValueError(f"{role}: unexpected page boundary")
    combined = "\n".join(pages[:-1])
    # Anchor the section start and look only through the observed fifth label.
    section = re.search(r"(?m)^266\.\s+\(1\)([\s\S]+)", combined)
    if section is None:
        raise ValueError(f"{role}: section 266 heading not found")
    actual = ("1", *re.findall(r"(?m)^\s*\((\d+)\) ", section[1]))
    if actual[:5] != labels:
        raise ValueError(f"{role}: first five physical labels differ")
    if not re.search(rf"(?m)^\({labels[2]}\) An auditor of a company shall have a duty to form an\b", pages[2]):
        raise ValueError(f"{role}: subsection-duty locator differs")
    return {"byte_count": len(raw), "sha256": digest, "pdf_page": last, "printed_page": last,
            "first_five_physical_labels": [int(x) for x in labels]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in PINS:
        parser.add_argument(role)
    args = parser.parse_args()
    try:
        report = {role: check(getattr(args, role), role) for role in PINS}
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"sources": report, "scope": "Act 777 s266 physical text labels only"}, sort_keys=True))

if __name__ == "__main__":
    main()
