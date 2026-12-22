# Act 638: keep the edition, appointment note, and amendment date separate

This replay checks the exact bytes of the Ministry of Home Affairs-hosted
Malay updated text and four records in the frozen corpus. It supplements
[#173](https://github.com/Whyme-Labs/malaysia-law-audit/issues/173);
the corpus English PDF, original appointment notification, and enacted
A1514 PDF are not inputs.

| Location in the [Malay updated text](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf) | What the page records |
| --- | --- |
| [p1](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf#page=1) | The edition is dated 15 October 2016. |
| [p2](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf#page=2) | 18 August 2016 refers to the latest amendment, A1514. |
| [p5](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf#page=5) | The historical note separately lists 1 August 2007 and cites P.U. (B) 287/2007, except paragraphs 6(a), 6(c), and 6(d). Section 1(2) provides for different dates for different provisions. |
| [pp16–17](https://moha.gov.my/utama/images/akta-pekeliling-garispanduan/bhg-kepenjaraan-antidadah-rela/akta/Akta_638_-_Akta_Agensi_Antidadah_Kebangsaan_2004.pdf#page=16) | The amendment tables attribute changes in principal sections 2 and 7 to A1514 and list 18 August 2016 for both. |

The [frozen README](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2004/638-national-anti-drugs-agency/README.md)
contains the title marker `Belum Berkuat Kuasa` and separately labels 18
August 2016 “In force,” while explaining this is the latest amendment date.
The amendment tables and frozen A1514 sections 2 and 3 distinguish that
date from the historical note. This discrepancy is a source metadata
observation, not a determination of current commencement or status for
any section, including the three excluded paragraphs.

## Replay exact local inputs

Save the linked Malay PDF (355,590 bytes; 17 pages; SHA-256
`cdf5707318cb5aec8833ad0168b10c2cbaa02c013ac1c1a5b181e33a798f7d34`).
With Python 3.10+, Poppler, and the pinned corpus checkout:

```sh
python3 scripts/act638_date_provenance.py --pdf act638-my.pdf --corpus /path/to/corpus
```

| Corpus record at `e2e0370cae38ddf8a944581bbabdbce4c56377a6` | Git blob |
| --- | --- |
| Act 638 README | `1135ff89bdba11abeafbbb8e8f5676885ca2e5f3` |
| Act 638 s1 | `f8a4f9acac67ddfdb45b2728331c3c48425792ba` |
| A1514 s2 (changes principal s2) | `36dd6f83b437dd248c4637a22a1dd7714a6c6649` |
| A1514 s3 (changes principal s7) | `c46343d48f3389dac576bd28abcd50b2b3cad13b` |

A mismatch exits 2 without a receipt. A successful receipt verifies only
the specified PDF and the four named blobs, not an entire checkout or
any later edition. This is a standalone check; the inactive-reference
coverage is unchanged.
