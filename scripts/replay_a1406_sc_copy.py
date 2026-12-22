"""Replay distinct section numbers in the Securities Commission's A1406 copy."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

SHA = "da3eb0a0c5bfb6631a3d7328d44fc93d87b057ab042cfe789a731e519e17f869"
SIZE = 579822


def need(ok, label):
    if not ok:
        raise ValueError(label)


def flat(text):
    return " ".join(text.split())


def marked(page, pattern, label):
    hits = list(re.finditer(pattern, page, re.MULTILINE))
    need(len(hits) == 1, label)
    return hits[0]


def check_metadata(meta):
    title = marked(meta, r"^Title:[ \t]+A BILL[ \t]*$", "SC copy PDF metadata title mismatch")
    return title.group().split(":", 1)[1].strip()


def check_pages(pages):
    need(len(pages) == 91, "SC copy physical page count mismatch")
    p1, p2, p15, p86, p87 = [pages[i - 1] for i in (1, 2, 15, 86, 87)]
    top = flat(p1)
    need(top.startswith("[C.I.F :3 October 2011 – P.U.(B) 518 /2011]"),
         "p1 editorial C.I.F. annotation mismatch")
    need("LAWS OF MALAYSIA Act A1406 CAPITAL MARKETS AND SERVICES (AMENDMENT) ACT 2011" in top and
         re.search(r"An Act to amend the Capital Markets and Services Act 2007\. \[\s*\] ENACTED", top),
         "p1 printed amendment identity or empty date bracket mismatch")
    marked(flat(p2), r"2\. The Capital Markets and Services Act 2007 \[Act 671\], which is referred to as the "
                      r"“principal Act” in this Act, is amended",
           "p2 Act 671 principal Act designation mismatch")

    title = marked(p15, r"^[ \t]*Deletion of section 68[ \t]*$", "p15 deletion heading mismatch")
    opening = marked(p15, r"^[ \t]*14\.[ \t]+The principal Act is amended by deleting section 68\.[ \t]*$",
                     "p15 A1406 s14 complete deletion command mismatch")
    following = marked(p15, r"^[ \t]*Amendment of section 69[ \t]*$", "p15 next heading mismatch")
    opening15 = marked(p15, r"^[ \t]*15\.[ \t]+Section 69", "p15 A1406 s15 opening mismatch")
    need(title.start() < opening.start() < following.start() < opening15.start(),
         "A1406 s14 is outside its own printed boundaries")

    save = marked(p86, r"^[ \t]*Savings and transitions in respect of futures contracts[ \t]*$",
                  "p86 A1406 savings heading mismatch")
    own68 = marked(p86, r"^[ \t]*68\.[ \t]+In respect of futures contracts", "p86 A1406 own s68 mismatch")
    need(save.start() < own68.start(), "p86 A1406 s68 heading order mismatch")
    own69 = marked(p87, r"^[ \t]*69\.[ \t]+\(1\)[ \t]+", "p87 A1406 own s69 mismatch")
    s70heading = marked(p87, r"^[ \t]*Savings in respect of the licenses issued in relation to futures contracts[ \t]*$",
                        "p87 A1406 s70 heading mismatch")
    own70 = marked(p87, r"^[ \t]*70\.[ \t]+\(1\)[ \t]+Without prejudice to the generality of section 68,",
                   "p87 A1406 s70 reference to own s68 mismatch")
    need(own69.start() < s70heading.start() < own70.start(),
         "p87 A1406 s70 heading order mismatch")


def replay(path):
    need(path.is_file(), "expected a regular SC-copy PDF")
    raw = path.read_bytes()
    need(len(raw) == SIZE and raw.startswith(b"%PDF-") and
         hashlib.sha256(raw).hexdigest() == SHA, "SC A1406 copy byte pin")
    report = subprocess.run(["pdfinfo", "-"], input=raw, capture_output=True, check=True, timeout=30)
    title = check_metadata(report.stdout.decode("utf-8"))
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-", "-"],
                          input=raw, capture_output=True, check=True, timeout=30)
    pages = text.stdout.decode("utf-8").removesuffix("\f").split("\f")
    check_pages(pages)
    return {
        "source_role": "Securities Commission Malaysia-listed annotated English A1406 copy",
        "sha256": SHA, "physical_pages": 91, "pdf_metadata_title": title,
        "page_1": {"printed_instrument": "Act A1406", "editorial_cif_annotation": "present",
                   "printed_date_bracket": "empty"},
        "principal_designation": {"physical_page": 2, "instrument": "Act 671"},
        "deletion_command": {"physical_page": 15, "amending_section": 14, "principal_section": 68},
        "amending_act_savings": {"section_68_page": 86, "section_70_reference_page": 87},
        "related_register_case": "inactive-10",
        "scope": "Source coordinates only; no original Gazette verification, batch replay or legal determination",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sc-copy", required=True, type=Path)
    args = p.parse_args()
    try:
        result = replay(args.sc_copy)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
