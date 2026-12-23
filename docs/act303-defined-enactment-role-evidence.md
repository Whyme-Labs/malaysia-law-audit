# Act 303 s135: defined enactment alias and mixed reference roles

This standalone replay checks **five** distinct frozen missing-target
occurrence IDs in the [historical v0.30 screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37).
It does not change either the separate 75/77-ID receipt inventory or the
inactive-reference batch's historical 14/19 exact-source result.

Physical page 12 of the AGC English Act 303 online updated-text reprint
defines the label *Administration Enactment* in s2(1), separately from
the preceding *Administration Act* definition. The former names Selangor
Enactment 3 of 1952 and contains distinct (a) and (b) branches. Physical
page 83 prints the same enactment identifier in the s135 heading and
uses the defined label after a mixed list of two Part designators, five
section designators and one paragraph designator. Only the five section
designators (155, 156, 158, 159 and 160) are the frozen candidate IDs.
The other three typed positions are noncandidate controls.

Both printed main-text blocks match the exact frozen corpus lines after
normalizing layout whitespace and explicitly separating the footnote
markers. Each printed page also has a separate note: p12 mentions
Putrajaya with P.U. (A) 247/2002, and p83 mentions Labuan with Act A828
section 8. The corpus retains the definition's star marker at s2 line 7,
but neither corpus file contains the corresponding note body; s135's
star is also omitted. The replay records those differences rather than
treating the PDF and corpus files as fully equivalent. The notes and
branch labels are not determinations of territorial applicability,
commencement, target presence, legal effect, or interpretation.

## Exact inputs and replay

- [AGC English Act 303 online updated-text reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20303%20%2811.3.2014%29.pdf):
  871,791 bytes, 89 physical pages, marked as at 1 January 2014.
  SHA-256 `76a4ed3ce9049e35c38a5eed5d586d8a980534054210356a374406e5d7d3d33c`.
  This is not the original Gazette or evidence of current law. The
  [pinned corpus metadata](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1984/303-islamic-family-law-federal-territory/README.md)
  cites this same publication route.
- [Frozen corpus s2 file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1984/303-islamic-family-law-federal-territory/s-002.md),
  lines 7, 9 and 11. Git blob `3ba47df795fa81919ddac86226a67020bbdba6f5`;
  SHA-256 `565cd4557075b2f9f1fd5c93ebd931218926158c66af307eece9be5f6026cdff`.
- [Frozen corpus s135 file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1984/303-islamic-family-law-federal-territory/s-135.md),
  line 3. Git blob `b1d1e385f9655d261eccc694045f5d0ce9992406`;
  SHA-256 `2d8e871cd9197e06d36bac40b2a54e791747bcf2ebede2e6833f641b9ba2ba26`.
  Export both files unchanged with `git show`.
- The exact frozen `reference-spans.json` and
  `reference-context-v30.json` sidecars, using the
  [Act 860 guide's regeneration instructions](act860-schedule-row20-evidence.md#exact-inputs-and-replay).
  SHA-256 pins respectively
  `1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd`
  and `ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a`.

From the audit checkout, with Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act303_defined_enactment_roles.py \
  --agc-pdf /path/to/act303-agc.pdf --corpus-s2 /path/to/s-002.md \
  --corpus-s135 /path/to/s-135.md \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits source and note-role metadata, the mixed typed roster,
five frozen IDs and their exact codepoint and UTF-8 spans. Expected
receipt SHA-256:
`8f1db143efcdef885a27b76d42c51755bdce7c4cd7125e649b20a88d3ece73ce`.
Mismatched pins, altered body or note boundaries, role rosters or frozen
review fields refuse with exit 2 and no receipt. No CI, classification
or legal state is changed. Keep PDFs, corpus files and generated receipts
out of Git.
