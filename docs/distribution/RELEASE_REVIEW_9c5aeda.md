# 9c5aeda release review — owner approval required

All six required native-plus-process gates passed. No commit, push, upload, tag, public asset replacement or issue closure has been performed.

Source `9c5aeda57bb6ddad1d4753afd6b5fe03052a6089`, executable SHA-256 `20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`. Both reconstructed and owner executables match. All 18 existing layout checks are reused. Original memory cancellation, missing-exit retry and subsequent successes remain separate, hash-bound attempts in [the official receipt](../benchmarks/distribution-9c5aeda.json).

| Gate | Native checks | Process completion | Fresh load seconds | Hot total seconds |
| --- | --- | --- | ---: | ---: |
| selector-7b | PASS | observed exit 0 | — | — |
| selector-27b | PASS | observed exit 0 | — | — |
| 7b-thinking | PASS | observed exit 0 | 146.938 | 0.484 |
| 7b-no-think | PASS | observed exit 0 | 11.547 | 0.688 |
| 27b-thinking | PASS | observed exit 0 | 352.406 | 74.5 |
| 27b-no-think | PASS | observed exit 0 | 21.125 | 6.515 |


The prior successful thinking receipt had no observed process exit code. It is retained as native evidence, not retrospectively labelled a successful execution. The additional thinking-only attempt is recorded with its actual native and process results. The non-thinking retry uses its hash-bound external process capture, without inventing a journal operation.

The two base archives remain unchanged. The update is applied last and the exact final EXE/source manifest is verified. Models and quantizations are unchanged. Fresh-process timing is not cold-cache timing. This round passed 32 targeted checks (evidence/finalization and installer fixtures); 35 unchanged application regressions are retained, not rerun.

## Scope and remaining acceptance

Runtime/model input reuse and all historical evidence are preserved. No model download, rebuild or full installation copy occurred in this finalization round. Full studio functionality, empty-cache peer provisioning, broader coding/agent quality and physical/mobile acceptance are not implied. All original requirements remain binding.

## Publication steps — not executed

1. Owner reviews the local diff, exact staged files, checksums and remaining acceptance boundaries.
2. Only after explicit authorization, upload the new immutable update component and evidence to the existing release; preserve previous assets/tags.
3. Verify remote digests, then separately authorize/push the index, bootstrap/restorer, documentation and tests to main. No force push or paid Actions.
4. Verify public reconstruction, post the reviewed issue #5 update, and keep the issue open until public validation is complete.

The review cannot contain its own hash or the hash of a checksum file that hashes it. SHA256SUMS covers the ten other files; the external finalization receipt independently hashes all eleven, including SHA256SUMS itself.


## Current staged assets

| File | Bytes | SHA-256 / verification |
| --- | ---: | --- |
| `Bootstrap-TTV.ps1` | 13816 | 5fbe0943722b4661f51aac7ab5e6c7040d5bd43ced2028525b94c8d08847eeb0 |
| `ISSUE_5_UPDATE_DRAFT.md` | 1156 | b911afc3c3823060e63182ec69e7fa3d6a04619d8b6837c69f6b76bb3b99af12 |
| `RELEASE_NOTES_9c5aeda.md` | 2849 | 37e31ef91edb03cdf49bbe02c579ca42d19bd56fff83344ada67ba8103082fb6 |
| `RELEASE_REVIEW_9c5aeda.md` | 4166 | See SHA256SUMS.txt; self-hash is not embedded here |
| `Restore-TTV.ps1` | 13015 | 3622abc45521b9779286803454a4a729667c33d2ae21ed870014f11b79e8c42d |
| `SHA256SUMS.txt` | 899 | Verified in the external finalization receipt; excludes itself |
| `TTV-update-9c5aeda.json` | 357 | 308745c0249f4519e4905f516d418a56edfaa9edc4e5f2454e38ce2959de9080 |
| `TTV-update-9c5aeda.zip.part01` | 94503812 | 660ce143168e3c41dffb4c5a0375c8792bbb000abcbabaaab84f256e087a023c |
| `distribution-9c5aeda.json` | 68417 | aaa3d79a87c7ece2005d86d1486f30cafb448f163645dfc82d09b06cd26044d2 |
| `distribution.json` | 1154 | 6373c7ce5aa204db7ffc088cc051b1cd97ffadadf84da4634f9564d86f03a7d7 |
| `model-dependencies-9c5aeda.json` | 2539 | 8f4b5314585a4b4031712ede5631e51c2ff639e605aaac3c3dd84bdb9c3da2c2 |
