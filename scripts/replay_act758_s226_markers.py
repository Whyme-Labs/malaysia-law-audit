"""Replay the physical Act 758 s226 opening marker in two exact editions."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


PINS = {
    "enacted": (839743, 180, "08f1cca9d21a7a529a461ac16ab42c2bf27e72a66391ef18e729f0583bbdf2ca"),
    "updated": (1918705, 307, "a2276e8f0cb8a77d416c4bdc23ca602b68f881ab0ddf515dbb22954a02f83824"),
}
BLOB = "bde1c4fbdf9aa7907a3577aada84dc4413eaa8d1"
OPENING = re.compile(r"226\.[ \t]*(\(1\)[ \t]*)?No person shall—")
REF = re.compile(r"(?m)^[ \t]*\(2\) Any person who contravenes subsection \(1\) commits an")


def read_pdf(role, path):
    size, count, pin = PINS[role]
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"{role}: PDF size, signature or SHA-256 mismatch")
    extracted = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=data, capture_output=True, check=True, timeout=30,
    ).stdout
    pages = extracted.decode("utf-8").removesuffix("\f").split("\f")
    if len(pages) != count:
        raise ValueError(f"{role}: physical page count mismatch")
    return pages


def verify_text(old, new):
    if "Act 758" not in old[0] or "Financial Services Act 2013" not in old[0]:
        raise ValueError("2013 enacted cover mismatch")
    if "Act 758" not in new[0] or "As at 2 January 2025" not in new[0]:
        raise ValueError("2025 updated cover mismatch")
    old_page, new_page, continuation = old[118], new[208], new[209]
    original = list(OPENING.finditer(old_page))
    updated = list(OPENING.finditer(new_page))
    if len(original) != 1 or not original[0].group(1):
        raise ValueError("2013 p119 expected one numbered s226 opening")
    if not REF.search(old_page, original[0].end()):
        raise ValueError("2013 p119 expected later subsection (2) reference")
    if len(updated) != 1 or updated[0].group(1):
        raise ValueError("2025 p209 expected one unnumbered s226 opening")
    if REF.search(new_page, updated[0].end()) or not REF.search(continuation):
        raise ValueError("2025 p210 subsection (2) reference mismatch")


def verify_corpus(path):
    with path.open("rb") as stream:
        data = stream.read(65537)
    if len(data) > 65536 or hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest() != BLOB:
        raise ValueError("exact corpus blob mismatch")
    lines = data.decode("utf-8").splitlines()
    if len(lines) < 21 or lines[2] != "226. No person shall—" or not REF.match(lines[20]):
        raise ValueError("corpus opening or later reference mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("enacted", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("corpus", type=Path)
    args = parser.parse_args()
    try:
        verify_text(read_pdf("enacted", args.enacted), read_pdf("updated", args.updated))
        verify_corpus(args.corpus)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print("Act 758 s226: 2013 p119 has the opening (1); 2025 p209 and the pinned corpus omit it.")
    print("The 2025 p210 and the corpus still show the later reference to subsection (1).")


if __name__ == "__main__":
    main()
