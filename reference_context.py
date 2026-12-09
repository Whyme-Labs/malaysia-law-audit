"""Conservative context boundaries for embedded legislative text.

A context flag is a reason to defer instrument resolution, not a finding
that a reference is valid or invalid. No target Act is inferred here.
"""
from __future__ import annotations
import re

NOTE = re.compile(r'^\s*\*{0,2}NOTE\s*[-—–:]\s*see\s+.*\bAmendment\b.*\bAct\b.*\bprovides?\b.*\bfollowing\b.*:\s*$', re.I)
INSERT = re.compile(r'\bamended\b.*\b(?:inserting|substituting)\b.*\bfollowing\b.*:\s*$', re.I)


def embedded_context(lines):
    """Map zero-based line indices to conservative context flags.

    Only an explicit amendment introduction followed by a curly-quoted
    block or a clearly introduced appended amendment note is recognized.
    Unclosed quotes and appended notes remain deferred through end of file.
    Inline defined terms do not open a context; nested quotes are counted.
    """
    flags = {}
    pending = False
    note = False
    depth = 0
    for i, line in enumerate(lines):
        if note:
            flags[i] = 'appended_amendment_note'
            continue
        if depth:
            flags[i] = 'quoted_amendment_insertion'
            depth = max(0, depth + line.count('“') - line.count('”'))
            continue
        if NOTE.search(line):
            note = True
            pending = False
            continue
        if pending and line.strip():
            pending = False
            if line.lstrip().startswith('“'):
                flags[i] = 'quoted_amendment_insertion'
                depth = max(0, line.count('“') - line.count('”'))
                continue
        if INSERT.search(line):
            pending = True
    return flags
