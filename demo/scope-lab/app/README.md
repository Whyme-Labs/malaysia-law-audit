# Malaysia Law Audit · Scope Lab

**Offline research showcase**, 25 December 2026. Extract the ZIP and open `index.html` in a browser. All screens and proof exercises run locally; source links are optional. Nothing is uploaded, and no credentials or real client information are required.

## Story

1. **The problem:** identical phrases do not establish an amendment's scope.
2. **Source trace:** Act 764 s16 insertion, Act 785 s21 target/words, Act 53 online updated text observations (2023 and 2026). Each has its own recorded source role and physical-page locator.
3. **Replay lab:** select correct scope, global replacement, wrong subsection, omission, or repeated edit. The JavaScript count projection runs live against the two pinned observation vectors. The result must distinguish mismatch from an atomic refusal.
4. **Formal proof:** exact source theorems from `formal/ScopedContent.lean`. The historical pinned full-stack CI run 51275007021 succeeded on exact repository main `e3801a5ce8e3774a48989d9cfa9ecfaeb27427da`; its validation script runs the scoped-content Lean module. No fresh Lean kernel is claimed in the browser. The token guard is a separate synthetic JavaScript exercise.
5. **Release gate:** assessment-year and calendar labels are not aligned legal times. The legal chronology and authority conclusion is withheld.

## Evidence and replay

The exact blobs are in `evidence/` and their pinned Git blob SHAs in `receipt.json`. All were fetched from the user's private repository (not a later branch). No corpus or publisher PDF is bundled. The metadata records manual page-image observations; no PDF byte authentication is claimed. Both dated updated texts explicitly disclaim authenticity. The complete v0.36 corpus replay requires its separate v0.35 residual output and corpus checkout; that full gate was not freshly rerun here.

Fresh local checks (Python 3 standard library):

```sh
python3 -B evidence/scoped_content_v36.py --self-test
python3 -B -OO evidence/scoped_content_v36.py --self-test
python3 -B build_data.py
```

The exact Python source's five tests passed in both modes. The build script independently recomputes the pinned four-row count projection, checks all three mutants and repeat refusal, verifies source blob identities and linkages, then runs the repository's exhaustive bounded synthetic benchmark (19,532 cases, zero disagreements). This freshly checkable model evidence is not a proof of legal interpretation, full PDF text equality, or universal parser correctness.

No legal advice, current-law determination, production authorization, public deployment or independent legal signoff is implied.

## UI verification

The desktop preview was clicked through in Chrome: four source cards, five replay modes, six theorem tabs, five token fixtures, and the final withheld gate. Screenshots were visually inspected. The results are recorded in `ui-test-receipt.json`. A portable Playwright harness (`test-ui.cjs`) covers these paths and mobile width checks if you have Playwright and Chromium installed; the local headless Chromium binary was unavailable here, so no mobile test pass is claimed. For a local web preview, run `python3 server.py --port 4173`.
