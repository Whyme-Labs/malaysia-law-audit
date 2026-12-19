"""Replay the Act 397 title evidence in three exact editions."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


SOURCES = {
    "amendment": (297_071, 12, "155377a48593a44478d4bc94a6231ef2762f73707f130e891fb1f27f74825242"),
    "reprint": (385_485, 22, "76c8e0c408a944ac65d9e39a55bffddfebda1d900c33e0853af6da4b0079a166"),
    "mida": (77_492, 8, "e1917bce2af60614246837b9eba0b0b664b809afcaaa5c11ac44d4c46a70e9b9"),
}


def read_pages(name, path):
    size, count, pin = SOURCES[name]
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"{name}: expected PDF size, signature or SHA-256 does not match")
    output = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
        input=data, capture_output=True, check=True, timeout=30,
    ).stdout
    pages = output.decode("utf-8").removesuffix("\f").split("\f")
    if len(pages) != count:
        raise ValueError(f"{name}: physical page count differs")
    return [" ".join(page.split()) for page in pages]


def check(a, r, m):
    if not ("Act A1399" in a[0] and re.search(
        r"3\. Subsection 1\(1\) of the principal Act is amended by substituting "
        r"for the word “Industrial” the word “Investment”\.", a[3],
    )):
        raise ValueError("A1399 s3 title amendment mismatch")
    references = (
        r"19\. \(1\) All references to the Malaysian Industrial Development Authority "
        r"\(Incorporation\) Act 1965 .*? references to the Malaysian Investment Development "
        r"Authority \(Incorporation\) Act 1965\. \(2\) The change of name of"
    )
    if not re.search(references, a[10]):
        raise ValueError("A1399 s19 references versus authority name mismatch")
    if not ("Act 397 MALAYSIAN INVESTMENT DEVELOPMENT AUTHORITY (INCORPORATION) ACT 1965" in r[0]
            and "As at 1 October 2014" in r[0]
            and re.search(r"A1399 which came into operation on .*?19 August 2011", r[1])):
        raise ValueError("Act 397 reprint cover or date note mismatch")
    if not ("MALAYSIAN INDUSTRIAL DEVELOPMENT AUTHORITY (INCORPORATION) ACT 1965 ACT 397" in m[0]
            and "This Act may be cited as the Malaysian Investment Development Authority "
                "(Incorporation) Act 1965." in m[1]):
        raise ValueError("MIDA same-document title distinction mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in SOURCES:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        check(*(read_pages(name, getattr(args, name)) for name in SOURCES))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print("A1399 title amendment confirmed; MIDA-hosted Act 397 retains Industrial on its cover and uses Investment in s1(1).")


if __name__ == "__main__":
    main()
