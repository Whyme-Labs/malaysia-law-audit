import argparse, hashlib, json, re, subprocess
from pathlib import Path

SHA = "c74520b2971a1ff19d88eda8c260dce32c766fa848d77e8f01faa9d33188943f"
REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
BLOBS = ("9c573217caa7fe2dbb393b4633fd72a886a73722",
         "404b4bbb91f6561f297c0202488c63d24143ded7")
PAIRS = (
    ("(11) A licensee who contravenes subsection (1), (2), (3), (7), (8) or",
     "(9) commits an offence."),
    ("(8) A licensee who contravenes subsection (1), (2), (3), (4), (5) or",
     "(6) commits an offence"),
)

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def seam(text, idx):
    a, b = map(re.escape, PAIRS[idx])
    need(len(re.findall(r"(?m)^[ \t]*"+a+r"[ \t]*\n[ \t]*"+b,text)) == 1,
         "expected distinct incomplete-list seam")

def verify_pdf(raw):
    need(len(raw) == 878923 and raw.startswith(b"%PDF-")
         and hashlib.sha256(raw).hexdigest() == SHA, "AGC PDF byte pin")
    p = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                       input=raw, check=True, capture_output=True).stdout.decode().removesuffix("\f").split("\f")
    need(len(p) == 97 and "Act 731 MONEY SERVICES BUSINESS ACT 2011 As at 1 October 2015"
         in " ".join(p[0].split()), "cover or page count")
    for i, (section, opening, closing) in enumerate([(31, 35, 37), (37, 41, 42)]):
        need(re.search(rf"(?m)^[ \t]*{section}\.[ \t]+\(1\)[ \t]+A licensee", p[opening-1]),
             "real parent section")
        following = list(re.finditer(rf"(?m)^[ \t]*{section+1}\.[ \t]+", p[closing-1]))
        need(len(following) == 1, "next section closes the physical scope")
        seam(p[closing-1][:following[0].start()], i)
    need(re.search(r"(?m)^[ \t]*\(12\) An auditor who contravenes subsection \(3\), \(4\) or \(6\)[ \t]*\n[ \t]*commits an offence\.",
                   p[36]), "separate auditor paragraph")

def verify_blob(raw, idx):
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode()+raw).hexdigest() == BLOBS[idx],
         "corpus role pin")
    text = re.sub(r"\n(?:[ \t]*\n)+", "\n", raw.decode())
    seam(text, idx)
    if idx == 0:
        need(re.search(r"(?m)^\(9\) The licensee shall submit", text), "s31 actual (9)")
    else:
        need(len(re.findall(r"(?m)^\(6\) (?!commits an offence)", text)) == 1, "s37 actual (6)")

def main():
    p = argparse.ArgumentParser()
    for name in ("pdf", "s31", "s37"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    try:
        verify_pdf(a.pdf.read_bytes())
        verify_blob(a.s31.read_bytes(), 0)
        verify_blob(a.s37.read_bytes(), 1)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        p.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps({"pdf_sha256": SHA, "physical_pages": [1, 35, 37, 41, 42],
                      "corpus_blobs": BLOBS, "corpus_revision_for_pins": REV,
                      "scope": "Printed and corpus line breaks only; no legal effect, correction or classification."}))

if __name__ == "__main__":
    main()
