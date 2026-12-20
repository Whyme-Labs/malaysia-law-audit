"""Replay the exact Act A1489 and 2017 Act 498 source PDFs."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PINS = {
    "A1489": (491945, 52, "ae863ed7724cd903da9bea3da74cd82663166aeb5438d082a5c72b4cd0b198f1"),
    "Act498": (833865, 148, "ee66b5faab7fb68568815b54cb466f639ea8cbe2b90d27563997cf63ee4a89be"),
}


def read(role, data):
    size, count, digest = PINS[role]
    if not (data.startswith(b"%PDF-") and len(data) == size
            and hashlib.sha256(data).hexdigest() == digest):
        raise ValueError(f"{role}: PDF bytes do not match the pin")
    result = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
        input=data, capture_output=True, check=True,
    )
    pages = result.stdout.decode("utf-8").removesuffix("\f").split("\f")
    if len(pages) != count:
        raise ValueError(f"{role}: unexpected page count")
    return pages


def expect(page, pattern, label):
    normalized = " ".join(page.casefold().split())
    count = len(re.findall(pattern, normalized))
    if count != 1:
        raise ValueError(f"{label}: expected one match, found {count}")


def verify(amendment, consolidation):
    expect(amendment[0], r"\bact a1489\b", "A1489 identity")
    expect(amendment[1], r"date of publication in the gazette (?:\.\s*)*18 june 2015\b",
           "A1489 Gazette publication date")
    expect(amendment[2], r"general amendment 2\.\s+the securities commission act 1993 "
           r"\[act 498\].*?inserting after the words .securities commission. wherever appearing "
           r"the word .malaysia. including in the long title, short title, parts and shoulder "
           r"notes of the principal act\.", "A1489 section 2 title command")
    expect(amendment[3], r"change in reference to short title of principal act 3\.\s+all "
           r"references to the securities commission act 1993 in any written law or document "
           r"shall, when this act comes into operation, be construed as references to the "
           r"securities commission malaysia act 1993\. change of name of commission 4\.",
           "A1489 section 3 title references")
    expect(consolidation[0], r"\bact 498\b", "Act 498 identity")
    expect(consolidation[11], r"\(1\) this act may be cited as the securities commission malaysia "
           r"act 1993\.\s*\[gen\. am\.? act a1489/2015\]", "Act 498 section 1 short title")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amendment", required=True, type=Path)
    parser.add_argument("--consolidation", required=True, type=Path)
    args = parser.parse_args()
    try:
        verify(read("A1489", args.amendment.read_bytes()),
               read("Act498", args.consolidation.read_bytes()))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({
        "verified": {
            "A1489": {"sha256": PINS["A1489"][2], "pages": [1, 2, 3, 4]},
            "Act498": {"sha256": PINS["Act498"][2], "pages": [1, 12]},
        },
        "scope": "Dated publication text only; no standalone commencement notice or legal effect verified",
    }, indent=2))


if __name__ == "__main__":
    main()
