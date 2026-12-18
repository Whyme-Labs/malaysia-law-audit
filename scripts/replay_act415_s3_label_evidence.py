"""Statistics Act 1965: check labels vs inline references on DOSM PDF page 5."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

PIN = "830e7e6d7cd52b8d8dbc9f37299da6abcd8d446b8404e51351819a40753055bf"

def verify_layout(text):
    # Marginal headings may precede the section number in layout output.
    scope = re.search(r"(?ms)^[^\n]*?\b3\. \(1\) (.+?)^[^\n]*?\b4\. \(1\) ", text)
    if scope is None:
        raise ValueError("section boundary mismatch")
    body = scope.group(1)
    labels = [1, *(int(n) for n in re.findall(r"(?m)^[ \t]*\(([0-9]+)\) ", body))]
    if labels != [1, 2, 3, 4]:
        raise ValueError("physical label sequence mismatch")
    if not re.search(r"(?m)^[ \t]*\(3\) Any officer who contravenes subsection \(2\) shall$", body):
        raise ValueError("opening label and internal reference mismatch")
    if "provisions of subsections (2) and (3)" not in body:
        raise ValueError("later cross-references missing")
    return labels

def verify(raw):
    if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("PDF signature or SHA-256 mismatch")
    text = subprocess.run(["pdftotext", "-f", "5", "-l", "5", "-layout", "-", "-"],
                          input=raw, stdout=subprocess.PIPE, check=True).stdout.decode()
    return {"sha256": PIN, "bytes": len(raw), "pdf_page": 5,
            "physical_labels": verify_layout(text), "scope": "Act 415 s3 source layout only"}

if __name__ == "__main__":
    try:
        print(json.dumps(verify(Path(sys.argv[1]).read_bytes()), sort_keys=True))
    except (IndexError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"BLOCKED: {exc}")
