"""Replay two physical page boundaries in the pinned March 2026 BNM Act 613 PDF."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


PDF_SIZE = 1_555_177
PDF_SHA256 = "71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda"


def guard_pdf(data):
    if (len(data) != PDF_SIZE or not data.startswith(b"%PDF-")
            or hashlib.sha256(data).hexdigest() != PDF_SHA256):
        raise ValueError("Act 613 PDF size, signature or SHA-256 mismatch")


def verify_pages(pages):
    if len(pages) != 184 or "As at 1 March 2026" not in pages[0]:
        raise ValueError("Act 613 edition or physical page count mismatch")
    lines = {n: [s.strip() for s in pages[n - 1].splitlines() if s.strip()]
             for n in (44, 45, 46, 47)}
    for n, page_lines in lines.items():
        if len(page_lines) < 4:
            raise ValueError(f"p{n}: not enough extracted lines")
    for n in (45, 47):
        page_lines = lines[n]
        if (not re.fullmatch(r"Anti-Money Laundering, Anti-Terrorism\s+" + str(n), page_lines[0])
                or page_lines[1:3] != ["Financing, Anti-Restricted Activity Financing",
                                       "and Proceeds of Unlawful Activities"]):
            raise ValueError(f"p{n}: running header mismatch")
    if not (lines[44][-4].startswith("(4) Any reporting institution")
            and lines[44][-1].endswith(".")
            and lines[45][3].startswith("22. (Deleted by Act A1761).")):
        raise ValueError("s21(4) end or next section mismatch")
    if not (lines[46][-4].startswith("(2) Any person who contravenes subsection (1)")
            and lines[46][-1].endswith("shall in addition be liable")
            and lines[47][3].startswith("to a fine not exceeding")):
        raise ValueError("s26(2) continuation mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Exact 1 March 2026 BNM Act 613 PDF")
    args = parser.parse_args()
    try:
        with args.pdf.open("rb") as stream:
            data = stream.read(PDF_SIZE + 1)
        guard_pdf(data)
        result = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
            input=data, capture_output=True, check=True, timeout=30,
        )
        verify_pages(result.stdout.decode("utf-8").removesuffix("\f").split("\f"))
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        parser.exit(2, f"{parser.prog}: {err}\n")
    print("Act 613: s21(4) ends on p44; s26(2) continues from p46 to p47 after the running header.")


if __name__ == "__main__":
    main()
