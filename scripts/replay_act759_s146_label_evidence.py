import argparse, hashlib, json, re, subprocess
from pathlib import Path

SHA = "d85dcdfd34e88f9b4f428d3dbc0baf7b01de036f820536ec7575130ad4a66e6d"
BLOB = "ca35b23afc25593c8f1fe5ad338b87aeae12e538"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
CLAUSE = "(7) Any person who fails to comply with conditions imposed by the Bank pursuant to subsection (2) or (3) or contravenes subsection (4) or (6) commits an offence and shall, on conviction, be"

def need(ok, message):
    if not ok:
        raise ValueError(message)

def verify(pdf, raw):
    need(pdf.startswith(b"%PDF-") and len(pdf) == 2271049 and hashlib.sha256(pdf).hexdigest() == SHA,
         "PDF byte pin")
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest() == BLOB,
         "corpus blob pin")
    t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                       input=pdf, capture_output=True, check=True).stdout.decode("utf-8")
    p = t.removesuffix("\f").split("\f")
    need(len(p) == 305, "PDF page count")
    norm = lambda x: " ".join(x.split())
    need("Act 759 ISLAMIC FINANCIAL SERVICES ACT 2013 As at 2 January 2025" in norm(p[0]),
         "printed date cover")
    need(len(re.findall(r"(?m)^[ \t]*146\.[ \t]+\(1\)[ \t]+An Islamic financial institution", p[141])) == 1,
         "p142 s146 opener")
    a = p[142]
    need(len(re.findall(r"(?m)^[ \t]*\(6\)[ \t]+Unless the court otherwise orders", a)) == 1,
         "p143 real (6)")
    need(norm(a).endswith(CLAUSE) and re.findall(r"(?m)^[ \t]*\(([1-9])\)[ \t]+", a)
         == ["2", "3", "4", "5", "6", "7"], "p143 (7) end and marker sequence")
    need(len(re.findall(r"(?m)contravenes[ \t]*\n[ \t]*subsection \(4\) or \(6\) commits", a)) == 1,
         "p143 wrap before word subsection")
    need(len(re.findall(r"(?ms)^[ \t]*liable to.*?^[ \t]*Division 5[ \t]*$.*?^[ \t]*147\.", p[143])) == 1,
         "p144 continuation before new division and section")
    ls = raw.decode("utf-8").splitlines()
    need(ls[20].startswith("(6) Unless the court otherwise orders") and ls[22].startswith(CLAUSE + " liable to"),
         "corpus lines 21 and 23")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pdf", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    a = p.parse_args()
    try:
        verify(a.pdf.read_bytes(), a.corpus.read_bytes())
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        p.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps({"pdf_sha256": SHA, "physical_pages": [1, 142, 143, 144],
                      "corpus_blob": BLOB, "corpus_revision_for_pin": REV,
                      "scope": "Dated source layout only; no corpus extraction lineage, legal effect or classification asserted."}))

if __name__ == "__main__":
    main()
