# Act 851 s3(11): two frozen range starts

This checks two deferred Act 851 tokens from the [frozen wider screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37), not an inactive-reference case. The audit's historical scanner retained `157` and `198` on two different lines. Physical page 11 prints two full, separate intervals, **157 to 197** and **198 to 239**, in the newly named Part XI of the Income Tax Act 1967. The parent line refers to section 30 of the amending Act 851. The printed structure does not turn that amending section number into a third range endpoint.

The two complete branches match the two pinned corpus lines after layout whitespace normalization. In the same PDF, physical page 37 shows the section 30 insertion command and starts the printed Part XI and its section 157. Section 197 starts on page 131, section 198 on page 132, and section 239 on page 164 before the closing quotation and the separate start of amending section 31. These are four checked physical labels within the insertion boundaries, not a replay of every section between them. The receipt does not enumerate the ranges, interpret their dates, verify current consolidated law, or alter either frozen ID or its disposition.

## Inputs and replay

- [Customs-hosted English Act 851 PDF](https://www.myttx.customs.gov.my/wp-content/uploads/2024/02/WJW23%EF%80%A21341-BI.pdf), the same 209-page, 905,417-byte exact publication used in the [Act 791 / Act 851 source-chain guide](inactive-target-review-v25.md#exact-pre-deletion-agc-act-791-and-separate-source-roles). SHA-256 `46521e728fd9b8ef3954cb5a04815939f749d9494ed5e5c60409a0131640b414`.
- [Exact corpus s3 file](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2023/851-finance-no-2/s-003.md), Git blob `bd6ea4f56cf53fed45a69d9f347f13982ba50e11`, SHA-256 `ebe3db44b607a4c6b4ce10fd925d1b821a9297db9633de1df8db8eceefb5bb6a`. Export the raw bytes at that pin using `git show`.
- Exact frozen `reference-spans.json` and `reference-context-v30.json` from the [retained metadata artifact](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48503067972/artifacts/16382416037). The [Act 860 guide](act860-schedule-row20-evidence.md#exact-inputs-and-replay) records both sidecar hashes and how to recreate them.

From the audit checkout, using Python 3.10+ and Poppler:

```sh
python3 scripts/replay_act851_range_roles.py \
  --customs-pdf /path/to/act851-customs.pdf --corpus-s3 /path/to/s-003.md \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits two frozen occurrence IDs and the literal endpoint and page metadata. Wrong bytes, swapped inputs, or failed layout/role checks return exit 2 without a receipt. This offline, opt-in check is not a workflow or coverage gate. Keep PDFs, corpus files and downloaded report archives out of Git.
