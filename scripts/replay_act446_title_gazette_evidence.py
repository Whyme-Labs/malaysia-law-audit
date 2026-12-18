import hashlib
import json
from pathlib import Path
import subprocess
import sys

SOURCES = (
    ("amendment", 4, "906ad49b8b2c4f22216eeddd5932de099a4c16a6f0ce65faeffe1b842ea9ae2b",
     ("in subsection (1), by substituting", "Housing, Accommodations", "in subsection (2), by substituting", "Federal Territory of Labuan")),
    ("gazette", 2, "b869003919de9fc5ba3e613a62d05bf923dd0d24454bad73c15012450e8a4f7d",
     ("[Act A1604], the Minister appoints 1 June 2020", "Dated 29 May 2020")),
    ("reprint", 7, "57ff6c87a58448bbe87335ec8bf4303984e4583c77236571d03c9cfe166146f3",
     ("1. (1) This Act may be cited as the", "Standards of Housing, Accommodations and Amenities Act 1990.",
      "(2) This Act shall apply to Peninsular Malaysia and the Federal Territory of Labuan.", "P.U. (B) 248/2020")),
)

def main(paths):
    if len(paths) != len(SOURCES):
        raise ValueError("expected amendment.pdf gazette.pdf reprint.pdf")
    result = {}
    for (role, page, pin, markers), path in zip(SOURCES, paths):
        raw = Path(path).read_bytes()
        if not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError(f"{role}: PDF signature or SHA-256 mismatch")
        text = subprocess.run(
            ["pdftotext", "-f", str(page), "-l", str(page), "-", "-"],
            input=raw, stdout=subprocess.PIPE, check=True,
        ).stdout.decode("utf-8")
        if not all(marker in " ".join(text.split()) for marker in markers):
            raise ValueError(f"{role}: pinned page locator mismatch")
        result[role] = {"sha256": pin, "byte_count": len(raw), "pdf_page": page, "printed_page": page}
    print(json.dumps({"scope": "Act446 source locators only", "sources": result}, sort_keys=True))

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"BLOCKED: {exc}")
