# Act 613: three value-dependent clauses in the dated BNM text

This offline replay compares the whole clauses in sections 4A(2), 28G(2)
and 51(5) with the pinned corpus. It normalizes layout whitespace only.
It does not calculate sanctions, infer fixed caps or commencement, establish
legal effect, or claim identity with a separately hosted edition. Source
coverage remains 14/19.

| Evidence | Physical PDF page / corpus line | Pin |
| --- | --- | --- |
| [BNM-hosted Act 613 updated text](https://www.bnm.gov.my/media/o0bjxemp/act_613_online_2026.pdf), as at 1 March 2026 | 184 pages, 1,555,177 bytes | SHA-256 `71592c46120cc401dbc283c14b7be3c843f503380046e86cc2ed0d334f30ecda` |
| s-004-a.md (4A(2)) | 21 / 5 | Git blob `610ae04271a5dc01489a5a1569c4883da1856ec4` |
| s-028-g.md (28G(2)) | 52 / 5 | Git blob `4888a36ac49e9b07d7778bef3473ccf1a6c28779` |
| s-051.md (51(5)) | 82 / 33 | Git blob `f002f6da4eb94a08514e40a221c0c17b30ba1f14` |

With Python 3.10+ and Poppler installed, save the linked PDF as
`act613.pdf`, and set `CORPUS` to the local
`lexifina/malaysia-law@e2e0370cae38ddf8a944581bbabdbce4c56377a6` checkout:

```sh
dir="$CORPUS/acts/2001/613-anti-money-laundering-anti-terrorism-financing-anti-restrict"
python3 scripts/act613_value_clause_evidence.py --pdf act613.pdf \
  --4a "$dir/s-004-a.md" --28g "$dir/s-028-g.md" --s51 "$dir/s-051.md"
```

Success prints one JSON record with the edition and corpus pins. A switched
corpus role or a one-byte change to any input prints no JSON and exits 2.
Section openings on pp. 21, 51 and 80 help anchor the selections; p. 52 also
marks the next section. The replay is separate from the validation stack and
does not change clause classifications or the coverage count.
