#!/usr/bin/env python3
"""Replay two literal wording anchors in pinned Act A1437 and Act 671 PDFs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

SOURCES = {
    "amendment": {
        "sha256": "94d75079be7efb73cb3a9adb12fcf58bfc497be796f4559663b8511b615bd65f",
        "bytes": 684473, "pages": 78, "first": 51, "has_of": (True, True),
        "cover": ("ACT A1437", "CAPITAL MARKETS AND SERVICES (AMENDMENT) ACT 2012"),
    },
    "consolidation": {
        "sha256": "50bae02cca28be0bee04606469bb80fae6503ea2b576c59891242dff11efae48",
        "bytes": 3977965, "pages": 638, "first": 394, "has_of": (False, True),
        "cover": ("CAPITAL MARKETS AND SERVICES ACT 2007", "(Act 671)",
                  "P.U.(A) 473/2025", "1 January 2026"),
    },
}
P_WORDING = re.compile(r"(?m)^\s*\(3\)\s+A trustee-manager who contravenes this section"
                       r"\s+commits\s+(of\s+)?an\s+offence\b")
Q_WORDING = re.compile(r"(?m)^\s*\(5\)\s+An officer or an agent of the trustee-manager"
                       r"\s+of a business trust\s+who\s+contravenes subsection \(1\) or \(2\)"
                       r"\s+commits\s+(of\s+)?an\s+offence\b")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def layout(data):
    result = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=data, capture_output=True, check=True, timeout=40,
    )
    pages = result.stdout.decode("utf-8").split("\f")
    if pages and not pages[-1]:
        pages.pop()
    return pages


def inspect_pages(role, pages):
    spec = SOURCES[role]
    require(len(pages) == spec["pages"], f"{role}: physical page count mismatch")
    cover = " ".join(pages[0].split())
    require(all(token in cover for token in spec["cover"]), f"{role}: cover markers mismatch")
    p_head, shared, q_clause = pages[spec["first"] - 1:spec["first"] + 2]
    p_start = re.findall(r"(?m)^[ \t]*256P\.\s*\(1\)", p_head)
    q_start = list(re.finditer(r"(?m)^[ \t]*256Q\.\s*\(1\)", shared))
    require(len(p_start) == len(q_start) == 1, f"{role}: section openers mismatch")
    p_matches = list(P_WORDING.finditer(shared))
    q_matches = list(Q_WORDING.finditer(q_clause))
    require(len(p_matches) == len(q_matches) == 1, f"{role}: clause uniqueness mismatch")
    require(p_matches[0].end() < q_start[0].start(), f"{role}: section order mismatch")
    observed = tuple(bool(match.group(1)) for match in (p_matches[0], q_matches[0]))
    require(observed == spec["has_of"], f"{role}: literal wording mismatch")
    return {
        "sha256": spec["sha256"], "physical_pages": spec["pages"],
        "256P(3)": {"physical_page": spec["first"] + 1, "includes_of": observed[0]},
        "256Q(5)": {"physical_page": spec["first"] + 2, "includes_of": observed[1]},
    }


def replay(role, path):
    spec = SOURCES[role]
    with path.open("rb") as stream:
        data = stream.read(spec["bytes"] + 1)
    require(len(data) == spec["bytes"] and hashlib.sha256(data).hexdigest() == spec["sha256"],
            f"{role}: pinned PDF byte size or SHA-256 mismatch")
    return inspect_pages(role, layout(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amendment", type=Path, required=True)
    parser.add_argument("--consolidation", type=Path, required=True)
    args = parser.parse_args()
    try:
        sources = {role: replay(role, getattr(args, role)) for role in SOURCES}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"replay failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"scope": "literal-source-comparison-only", "sources": sources},
                     sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
