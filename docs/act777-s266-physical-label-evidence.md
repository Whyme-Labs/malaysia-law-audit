# Act 777 section 266: physical labels in two SSM editions

This narrow replay supports [issue #177](https://github.com/Whyme-Labs/malaysia-law-audit/issues/177). It verifies what the source pages print, not the correct legal reading of a provision.

| Edition | Source | SHA-256 | Duty-paragraph page |
| --- | --- | --- | --- |
| 2016 Act as enacted | [SSM PDF](https://www.ssm.com.my/acts/aktaBI_20160915_CompaniesAct2016Act777.pdf) | `7423c7e7af97860f2364d478afa59cbd6a6115fe89828420be777fad85c1b55e` | 272 |
| Online updated text as at 31 January 2025 | [SSM PDF](https://www.ssm.com.my/Pages/Legal_Framework/Document/Companies%20Act%202016_as%20at%2031%20January%202025.pdf) | `c7026bcfa45fede144cf4e6b958e16980397c8f68a52bbbc7bac135710fb1124` | 300 |

Save the two exact bytes as `enacted-2016.pdf` and `updated-2025.pdf`. With Python 3 and Poppler:

    python3 -B scripts/replay_act777_s266_label_evidence.py enacted-2016.pdf updated-2025.pdf

The expected first five printed markers are 1, 2, 3, 4, 5 (2016) and 1, 2, 2, 4, 5 (2025). The checker binds the disputed marker to the same opening auditor-duty wording in both PDF editions. Swapping the two input paths must refuse the replay. The online edition disclaims being an authentic text. No correction, rule applicability, corpus identity change, or inactive-reference review promotion is implied.
