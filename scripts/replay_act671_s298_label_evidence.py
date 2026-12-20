import argparse, hashlib, json, re, subprocess
from pathlib import Path

SHA = "50bae02cca28be0bee04606469bb80fae6503ea2b576c59891242dff11efae48"
BLOB = "4695bcef5fdd1aa3c5b584343ce32b6dfaf717d5"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
START = "(5) A management company who contravenes subsection (1), (2),"

def need(ok, why):
    if not ok:
        raise ValueError(why)

def markers(t):
    return re.findall(r"(?m)^[ \t]*\(([1-9])\)[ \t]+", t)

def check_pdf(raw):
    need(raw.startswith(b"%PDF-") and len(raw) == 3977965 and hashlib.sha256(raw).hexdigest() == SHA,
         "SC PDF byte pin")
    t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                       input=raw, capture_output=True, check=True).stdout.decode("utf-8")
    p = t.removesuffix("\f").split("\f")
    need(len(p) == 638, "SC PDF page count")
    cover = " ".join(p[0].split())
    need(all(x in cover for x in ("(Act 671)", "P.U.(A) 473/2025", "1 January 2026")), "SC edition cover")
    first = p[464].split("Duty of management company to lodge returns, etc.")
    need(len(first) == 2 and markers(first[1]) == ["2", "3", "4"]
         and re.search(r"(?m)^298\.[ \t]+\(1\)[ \t]+A management company", first[1]), "p465 parent markers")
    top = p[465].split("Duty of management company to replace trustee")
    need(len(top) == 2 and markers(top[0]) == ["5"]
         and re.search(r"(?m)^299\.[ \t]+\(1\)[ \t]+A management company", top[1]), "p466 boundaries")
    lines = [" ".join(line.split()) for line in top[0].splitlines() if line.strip()]
    need(lines[-2:] == [START + " (3) or (4)", "commits an offence."], "p466 inline subsection reference")

def check_corpus(raw):
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest() == BLOB, "corpus blob pin")
    t = raw.decode("utf-8")
    lines = t.splitlines()
    need(lines[10].startswith("(3) A management company shall") and
         lines[18:21] == [START, "", "(3) or (4) commits an offence."] and
         markers(t) == ["2", "3", "4", "5", "3"], "corpus distinct line-start markers")

def main():
    p = argparse.ArgumentParser(description="Replay the Act 671 s298 inline and wrapped witnesses.")
    p.add_argument("--pdf", required=True, type=Path)
    p.add_argument("--corpus-section", required=True, type=Path)
    args = p.parse_args()
    try:
        check_pdf(args.pdf.read_bytes())
        check_corpus(args.corpus_section.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"pdf_sha256": SHA, "physical_pages": [1, 465, 466],
                      "corpus_blob": BLOB, "corpus_revision_for_pin": REV,
                      "scope": "Dated publication and selected corpus layout only; no direct extraction lineage, classification or legal effect asserted."}, indent=2))

if __name__ == "__main__":
    main()
