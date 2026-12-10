# v0.29: Stable source-span reference identities

Refs #36, #34 and #29. The v0.28 runner validated 671 frozen instrument reports and 440 missing-target occurrences, but exposed 11 repeated line-key groups containing 23 occurrences. A key comprising path, line, target and file SHA256 cannot distinguish those tokens.

This release leaves the frozen scanner and all baseline reports unchanged. It independently replays every instrument report, then aligns the 459 missing/inactive rows to the original scanner's ordered regex token matches. Each token has a source Git blob, Unicode code-point span, UTF-8 byte span, original report and ordinal, and a revision-bound SHA256 identity. Duplicate or missing matches, source drift, changed scan output, ordering and context inconsistencies are hard failures. Scope remains review-only; repeated references are not legislative defects.

Expected pinned inventory: 671 instruments, 440 missing, 19 inactive, 459 span IDs; 11 repeated missing-key groups and 23 occurrences. The output is metadata-only and contains no source provisions. It does not automatically classify or promote any of the 327 remaining missing-target occurrences.

```bash
python3 reference_spans.py --self-test
python3 reference_spans.py .cache/malaysia-law --output /tmp/reference-spans.json
```

The consolidated research stack now includes both commands. The home-ci-01 workflow uploads the generated metadata-only reference index when available. Full checkout execution status must be checked in CI before treating the expected counts as confirmed.
