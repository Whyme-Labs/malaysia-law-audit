import argparse, hashlib, json, re, subprocess
from pathlib import Path

REV = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
BLOB = "f5775d0957e399e4eab95409434bf3ccbbcc50a6"
PINS = {
    "bnm": (839743, 180, "08f1cca9d21a7a529a461ac16ab42c2bf27e72a66391ef18e729f0583bbdf2ca", 78, 79, "4"),
    "agc": (1918705, 307, "a2276e8f0cb8a77d416c4bdc23ca602b68f881ab0ddf515dbb22954a02f83824", 139, 140, "6"),
}
START = "(7) Any person who fails to comply with conditions imposed by the Bank pursuant to subsection (2) or (3) or contravenes subsection"
TAIL = "commits an offence"

def need(ok, what):
    if not ok:
        raise ValueError(what)

def pages(raw, role):
    size, count, sha, prev, target, leading = PINS[role]
    need(len(raw) == size and raw.startswith(b"%PDF-") and hashlib.sha256(raw).hexdigest() == sha,
         f"{role}: PDF byte pin")
    out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                         input=raw, capture_output=True, check=True).stdout.decode("utf-8")
    p = out.removesuffix("\f").split("\f")
    need(len(p) == count, f"{role}: page count")
    need(len(re.findall(r"(?m)^[ \t]*\(6\)[ \t]+Unless the court otherwise orders", p[prev-1])) == 1,
         f"{role}: genuine opener (6)")
    t = p[target-1]
    begin = re.findall(r"(?ms)^[ \t]*(\(7\)[ \t]+Any person who fails to comply with conditions imposed by.*?)(?=^[ \t]*Division 5[ \t]*$)", t)
    need(len(begin) == 1 and re.search(r"(?m)135\.[ \t]+This Division", t), f"{role}: section 134 closing boundary")
    text = begin[0]
    need(" ".join(text.split()).startswith(START + " (4) or (6) " + TAIL), f"{role}: reference order")
    anchors = re.findall(r"(?m)^[ \t]*\(([1-9])\)[ \t]+", text)
    need(anchors == ["7", leading], f"{role}: raw line-start sequence")
    seam = r"(?m)subsection[ \t]*\n[ \t]*\(4\) or \(6\) commits" if role == "bnm" else r"(?m)\(4\) or[ \t]*\n[ \t]*\(6\) commits"
    need(len(re.findall(seam, text)) == 1, f"{role}: line break witness")

def corpus(raw):
    need(hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest() == BLOB, "corpus blob pin")
    ls = raw.decode("utf-8").splitlines()
    need(ls[20].startswith("(6) Unless the court otherwise orders") and
         ls[22:24] == [START + " (4) or", ""] and ls[24].startswith("(6) " + TAIL), "corpus line break witness")

def main():
    p = argparse.ArgumentParser(description="Replay Act 758 s134 line-start reference witnesses.")
    for name in ("bnm", "agc", "corpus"):
        p.add_argument("--" + name, required=True, type=Path)
    args = p.parse_args()
    try:
        pages(args.bnm.read_bytes(), "bnm")
        pages(args.agc.read_bytes(), "agc")
        corpus(args.corpus.read_bytes())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"pdf_sha256": {k: v[2] for k, v in PINS.items()},
                      "physical_pages": {k: list(v[3:5]) for k, v in PINS.items()},
                      "corpus_blob": BLOB, "corpus_revision_for_pin": REV,
                      "scope": "Dated publication and corpus layout only; no direct extraction lineage or legal effect asserted."}, indent=2))

if __name__ == "__main__":
    main()
