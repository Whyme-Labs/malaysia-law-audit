# Act 860 Second Schedule: row 20 column provenance

One source-layout replay for the broader [missing-target screening inventory](https://github.com/Whyme-Labs/malaysia-law-audit/issues/37), not the separate 19 inactive-reference rows. The exact v0.30 report retained 43 deferred Act 860 occurrences; this check replays six of them on one flattened line. It assigns no case disposition and does not verify the named target's contents, applicability or legal effect.

In the [English AGC Act 860 PDF](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/2430998_BI/Act%20860.pdf), the Second Schedule opens on physical page 33. On page 34, item 20 names Act 716 in the **Written Laws** column and lists provision designators in a separate **Description** column. The pinned corpus stores the schedule tail in the file named `s-025.md`; line 534 interleaves the two columns and appends the repeat header from page 35. Of the six exact scanner tokens on that line, `2010` is part of the named Act's title, while `25A`, `29`, `45`, `60` and `61` are in the description's section list. The check retains all six frozen occurrence IDs and never edits the old report.

## Exact inputs and replay

- AGC PDF: 457,348 bytes, 35 pages, SHA-256 `0fd4424224b4a8cbafb80faf3a4f8ef73989466d8a6d6aa92f4250de7d5fba49`.
- [Corpus file at the frozen revision](https://github.com/lexifina/malaysia-law/blob/e2e0370cae38ddf8a944581bbabdbce4c56377a6/acts/2024/860-malaysia-border-control-and-protection-agency/s-025.md): Git blob `dac3f521912a52712a7965c2180f93c43b1b5594`, SHA-256 `2186713f1bbbe9d5912508ac82582b1859df5eb4f49780f81acedaaebec72e97`. Export raw bytes from the pinned corpus checkout with `git show`; do not re-save as edited text.
- The retained [v0.30 run artifact](https://github.com/Whyme-Labs/malaysia-law-audit/actions/runs/48503067972/artifacts/16382416037) (historical run, access and retention apply) contains both metadata sidecars. ZIP SHA-256: `f211621f2561e1a16c30dc1d62834ee5981b6042924c2a847c80bab460566399`. Extract the two files without editing. The checker pins the individual byte hashes: spans `1af83981c5168687cb9db14dc2d37109cdc800cdc7e783adc51f7ae5bea435fd`; context `ae22b9c89ff9023ed9d16cb5566738b1e5641ea39083cb27c60954a13c4d6a6a`. If the artifact expires, recreate these metadata sidecars in a separate detached audit checkout at [the exact v0.30 run revision](https://github.com/Whyme-Labs/malaysia-law-audit/commit/bf10017a6b98b84c2708bbd3215545d15e75d59b) with the [pinned corpus revision](https://github.com/lexifina/malaysia-law/commit/e2e0370cae38ddf8a944581bbabdbce4c56377a6). Start in the detached audit checkout. Set `CORPUS` to the clean detached corpus checkout and `OUT` to an existing empty directory outside both checkouts:

  ```sh
  test "$(git rev-parse HEAD)" = bf10017a6b98b84c2708bbd3215545d15e75d59b &&
  test "$(git -C "$CORPUS" rev-parse HEAD)" = e2e0370cae38ddf8a944581bbabdbce4c56377a6 &&
  test -z "$(git status --porcelain)" &&
  test -z "$(git -C "$CORPUS" status --porcelain)" &&
  python3 -B reference_spans.py "$CORPUS" --output "$OUT/reference-spans.json" &&
  python3 -B reference_context_v30.py "$CORPUS" --spans "$OUT/reference-spans.json" \
    --output "$OUT/reference-context-v30.json" &&
  sha256sum "$OUT/reference-spans.json" "$OUT/reference-context-v30.json"
  ```

  Verified from those two clean, shallow detached checkouts with Python 3.12.16: after checkout, the generators took about 26 and 3 seconds respectively. Both regenerated files matched the SHA-256 pins above and the retained files byte for byte; the archive itself was not an input. The regenerated files also reproduced the complete Act 860 receipt and passed the existing 75-ID union check. Match both expected hashes before reusing the files; do not substitute a newer report.

From the checkout with this checker, using Python 3.10+ and Poppler `pdftotext`:

```sh
python3 scripts/replay_act860_schedule_row20.py \
  --agc-pdf /path/to/act860-agc.pdf --corpus-s25 /path/to/act860-s25.md \
  --spans /path/to/reference-spans.json --context /path/to/reference-context-v30.json
```

Exit 0 emits six metadata records and the physical page roles. Wrong bytes or mismatched anchors fail with exit 2 and no JSON receipt. The command is opt-in, offline and not a CI or inactive-target batch gate. Do not commit source PDFs, corpus blobs, or downloaded report bundles.

## Replay the complete frozen Act 860 cluster

Add `--all-frozen-occurrences` to the same command. This mode retains the original row-20 command and byte-identical receipt when the flag is omitted. It accounts for **43/43 frozen Act 860 occurrences**, including the six above, across 14 Second Schedule items on physical pages 34–35. No other Act or schedule item is adjudicated.

| Geometry in the PDF | Items with frozen tokens | Frozen occurrences |
| --- | ---: | ---: |
| Both text columns wrap | 3 | 18 |
| Description only wraps | 2 | 16 |
| Written Laws only wraps | 6 | 6 |
| Neither text column wraps | 3 | 3 |
| Total | 14 | 43 |

The checker views the two pages with their distinct horizontal offsets, confirms the headings and complete printed item ranges, joins adjacent glyph fragments for lettered designators, and cross-checks each item's Act number with the frozen corpus. It distinguishes explicit section lists from Part and paragraph references. For example, item 16's **Description** wraps across three physical lines; the replay keeps 15 frozen section spans, including letter suffixes, as separate IDs rather than treating a visual wrap as a new row. Item 20 is the title-year control. The 43 IDs remain exactly the original report's 43; the metadata output reports **42** description section designators and **one** written-law title year.

This accounts for every Act 860 occurrence's printed-column role in the original screening batch. It does **not** check target presence in the Act named by a row, resolve a review disposition, edit the immutable reports, or affect inactive-reference coverage. It is restricted to the pinned PDF edition and requires Poppler's `-bbox-layout` output. Do not reuse calibrated geometry with a different edition.
