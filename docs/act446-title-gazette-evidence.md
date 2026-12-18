# Act 446: title, territorial wording, and Gazette locators

This source-only follow-up to [#185](https://github.com/Whyme-Labs/malaysia-law-audit/issues/185) verifies the amendment, Gazette notice, and updated Act as distinct inputs. It does not infer when a provision applies to a case or alter review status.

| Role | JTKSM source | PDF and printed page |
| --- | --- | --- |
| A1604 amendment | [PDF](https://jtksm.mohr.gov.my/sites/default/files/2022-11/akta%20standard%20minimum%20perumahan%20kemudahan%20pekerja%20pindaan%202019_bi%20%281%29.pdf) | 4: paragraph 4(a) changes the short title; 4(b) changes the territorial wording |
| P.U. (B) 248/2020 | [Gazette PDF](https://jtksm.mohr.gov.my/sites/default/files/2022-11/warta%20akta%20standard%20minimum%20perumahan%20dan%20kemudahan%20pekerja%20pindaan%202019.pdf) | 2: appointment of 1 June 2020; separately dated 29 May 2020 |
| Act 446 updated text | [PDF](https://jtksm.mohr.gov.my/sites/default/files/2023-03/2.%20Employees%20Minimum%20Standards%20of%20Housing%2C%20Accomodations%20and%20emenities%20Act%201990.pdf) | 7: updated title and territory appear in separate subsections |

With Python and Poppler installed, save those exact PDFs under the names in the following command. The script checks their SHA-256 pins before reading the relevant pages.

    python3 -B scripts/replay_act446_title_gazette_evidence.py amendment.pdf gazette.pdf reprint.pdf

Swapping either input's role must fail with no receipt. Inactive-reference batch coverage remains a separate result.
