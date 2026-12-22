# Act 564: the amendment cutoff is not an appointment date

This replay checks the exact [AGC-hosted 2006 reprint](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20564%20Reprint%202006.pdf)
cited by the frozen corpus. It supplements source review in
[#173](https://github.com/Whyme-Labs/malaysia-law-audit/issues/173);
it does not resolve current commencement or the legal effect of any provision.

| Physical page | What it records |
| --- | --- |
| [p1](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20564%20Reprint%202006.pdf#page=1) | The reprint incorporates amendments up to 1 January 2006. |
| [p2](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20564%20Reprint%202006.pdf#page=2) | Royal assent is dated 18 June 1997 and Gazette publication is dated 30 June 1997. |
| [p5](https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%20564%20Reprint%202006.pdf#page=5) | The operation-date bracket is empty. The whole of section 1 matches the pinned corpus after normalizing layout whitespace. Subsection 1(2) refers to an appointment by Gazette notification and provides for different dates for different provisions. |

The [frozen README](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/1997/564-telemedicine/README.md)
has a `Belum Berkuat Kuasa` title marker and an `In force: 2006-01-01`
label; its own explanation identifies the date as the amendment cutoff.
Keep both literal metadata fields separate from evidence of a commencement
appointment. The [Ministry's administrative entry](https://www.moh.gov.my/en/publications-and-reports/policies-act-policies-guide-lines/akta-kesihatan/senarai-akta-kesihatan/telemedicine-act-1997)
reports its status separately and is not an input to this replay. No other
publication or appointment instrument is verified here.

## Replay exact local inputs

Save the linked AGC reprint (328,720 bytes and 11 pages), SHA-256
`f139a4c2abd3fa9ece609dd13ae7116c80cd9be8ba5410284733c1c1d2a25552`.
With Python 3.10+, Poppler, and the pinned corpus checkout:

```sh
python3 scripts/act564_date_provenance.py --pdf act564-reprint.pdf --corpus /path/to/corpus
```

| Corpus record at `e2e0370cae38ddf8a944581bbabdbce4c56377a6` | Git blob |
| --- | --- |
| Act 564 README | `daa44bbc2a67f352dcae7b7b6c9dac6537b388a1` |
| Act 564 s1 | `b20d409aa00e815c65d8a998dbb6b3eb3a28b1d5` |

Mismatches exit 2 without a receipt. Success verifies this PDF and the
two named corpus blobs, not an entire checkout or any later edition.
This standalone check does not affect the inactive-reference batch.
