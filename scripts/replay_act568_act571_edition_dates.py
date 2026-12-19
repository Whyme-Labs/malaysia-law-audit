"""Replay the edition-date and section 1 evidence for Acts 568 and 571."""
import argparse
from pathlib import Path
import hashlib
import re
import subprocess


RECORDS = {
    "568": {
        "title": "Lembaga Kemajuan Johor Tenggara (Dissolution) Act 1997",
        "basis": "As at 1 December 2011",
        "date": "2011-12-01", "pages": 10, "section": 5, "size": 163108,
        "pdf": "b0439f17ab387498c209cfc65b660468b4340abf977d55b6d3ade49b31d3bc62",
        "README.md": "b796daad45f9568ca1c79a632ad65fd94a0b4628",
        "s-001.md": "08331c5ef9d7efac7d54b743062e5b5b33cf7d9b",
    },
    "571": {
        "title": "Bank Simpanan Nasional Berhad Act 1997",
        "basis": "Incorporating all amendments up to 1 January 2006",
        "date": "2006-01-01", "pages": 96, "section": 9, "size": 176408,
        "pdf": "a8712013d24bb1d5d774cfe7e92cd445f30b4d74a20e54e9af6a4891ce6633d8",
        "README.md": "a6c321bbf33ece7b697e0f792db938c547ceb367",
        "s-001.md": "ba73460620342385a3bc322fea7cb0350a0d5130",
    },
}


def clause(title):
    return (f"1. This Act may be cited as the {title} and shall come into force on such date "
            "as the Minister may, by notification in the Gazette, appoint.")


def read_pdf(path, record):
    with path.open("rb") as stream:
        data = stream.read(record["size"] + 1)
    if (len(data) != record["size"] or not data.startswith(b"%PDF-")
            or hashlib.sha256(data).hexdigest() != record["pdf"]):
        raise ValueError("PDF role fingerprint mismatch")
    output = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=data,
        capture_output=True, check=True, timeout=30,
    ).stdout
    pages = output.decode("utf-8").removesuffix("\f").split("\f")
    return [" ".join(page.split()) for page in pages]


def check_pages(act, r, pages):
    if len(pages) != r["pages"] or f'Act {act} {r["title"].upper()} {r["basis"]}' not in pages[0]:
        raise ValueError(f"Act {act}: edition cover mismatch")
    page = pages[r["section"] - 1]
    if not re.search(r"\[\s*\]\s+BE IT ENACTED", page):
        raise ValueError(f"Act {act}: blank pre-enactment bracket mismatch")
    if clause(r["title"]) not in page:
        raise ValueError(f"Act {act}: section 1 appointment clause mismatch")


def read_blob(path, pin):
    with path.open("rb") as stream:
        data = stream.read(65537)
    git_header = f"blob {len(data)}\0".encode("ascii")
    if len(data) > 65536 or hashlib.sha1(git_header + data).hexdigest() != pin:
        raise ValueError(f"{path.name}: exact corpus blob mismatch")
    return data.decode("utf-8").splitlines()


def check_corpus(act, r, folder):
    readme = read_blob(folder / "README.md", r["README.md"])
    section = read_blob(folder / "s-001.md", r["s-001.md"])
    if (readme[0] != f'# {r["title"]} [Act {act}]'
            or "(Belum Berkuat Kuasa)" not in readme[2]
            or not readme[4].startswith(f'In force: {r["date"]} (the day')
            or section[2] != clause(r["title"])):
        raise ValueError(f"Act {act}: corpus title, label basis or clause mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for act in RECORDS:
        parser.add_argument(f"pdf_{act}", type=Path)
        parser.add_argument(f"corpus_{act}", type=Path)
    args = parser.parse_args()
    results = []
    try:
        for act, r in RECORDS.items():
            check_pages(act, r, read_pdf(getattr(args, f"pdf_{act}"), r))
            check_corpus(act, r, getattr(args, f"corpus_{act}"))
            results.append(f'{act}: p1 edition basis "{r["basis"]}"; section 1 wording on physical '
                           f'p{r["section"]}; matched both pinned corpus blobs.')
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print("\n".join(results))
    print("No operative commencement date determined.")


if __name__ == "__main__":
    main()
