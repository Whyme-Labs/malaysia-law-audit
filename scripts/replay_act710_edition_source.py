import argparse, hashlib, json, subprocess
from pathlib import Path

REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
BLOB = "39f077161fdd0f73f6a7dd9d99db835dc2f6d9ec"
PINS = {
    "august": (634602, 88, "49c6ad5a8c1cb22cf3da7cc3538e4c3ee23e60549eb61766b581070a1125a6fc",
               "August", "ONLINE VERSION OF UPDATED TEXT OF REPRINT", "this text is NOT AN AUTHENTIC TEXT.", 9),
    "november": (518793, 80, "099d00de95be67f6ce4cc3c5eb63fe80140a8b68d56f050056ece06166dcd059",
                 "November", "LAWS OF MALAYSIA REPRINT", "PUBLISHED BY THE COMMISSIONER OF LAW REVISION, MALAYSIA", 7),
}
CLAUSE = "(2) This Act comes into operation on a date to be appointed by the Minister by notification in the Gazette, and the Minister may appoint different dates for different provisions of this Act."

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def check_pdf(raw, role):
    size, count, sha, month, role_a, role_b, page = PINS[role]
    need(raw.startswith(b"%PDF-") and len(raw) == size and hashlib.sha256(raw).hexdigest() == sha,
         f"{role}: PDF byte pin")
    t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                       input=raw, capture_output=True, check=True).stdout.decode("utf-8")
    pages = t.removesuffix("\f").split("\f")
    need(len(pages) == count, f"{role}: page count")
    cover, body = (" ".join(pages[i].split()) for i in (0, page - 1))
    need(f"Act 710 CREDIT REPORTING AGENCIES ACT 2010 As at 1 {month} 2024" in cover
         and role_a in cover and role_b in cover, f"{role}: date and edition role")
    need(body.count("[15 January 2014; P.U. (B) 12/2014] ENACTED by the Parliament") == 1
         and body.count(CLAUSE + " Interpretation") == 1, f"{role}: bracket note and separate s1(2)")

def check_metadata(raw):
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode() + raw).hexdigest() == BLOB, "corpus blob pin")
    need(raw.decode("utf-8").splitlines()[4] == 'In force: 2024-11-01 (the day the reprint states its text is "As at").',
         "corpus metadata date")

def main():
    p = argparse.ArgumentParser()
    for key in ("august", "november", "readme"):
        p.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    try:
        check_pdf(a.august.read_bytes(), "august")
        check_pdf(a.november.read_bytes(), "november")
        check_metadata(a.readme.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        p.exit(2, f"BLOCKED: {e}\n")
    print(json.dumps({"pdf_sha256": {k: v[2] for k, v in PINS.items()},
                      "physical_pages": {k: [1, v[6]] for k, v in PINS.items()},
                      "corpus_blob": BLOB, "corpus_revision_for_pin": REV,
                      "scope": "Publication wording and selected metadata only; no original notice or legal effect verified."}))

if __name__ == "__main__":
    main()
