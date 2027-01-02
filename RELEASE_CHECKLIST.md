# Release acceptance

All individual requirements and acceptance checks remain in the
[registry and matrix](docs/requirements/README.md). The [entire previous checklist](docs/history/root/RELEASE_CHECKLIST.md),
including its original checkbox lines, descriptions, flags and decisions, is
preserved unchanged. Historical flags alone are not current verification.

| Gate | Recorded status and boundary |
| --- | --- |
| Audio studios, initial Image Studio and Image to Image | Owner acceptance preserved; only explicitly authorized expansion is post-release |
| Text to Video initial gate | Owner accepted for now; wider requirements remain tracked |
| Genuine CPU training | Tested lifecycle evidence preserved for the tested configuration; not universal architecture coverage |
| Published binary | 9c5aeda, owner-approved, 11 assets verified; historical 727a055 retained |
| Historical reference USB binary | 904132b, separate exact identity/evidence retained |
| Current owner USB binary | 9c5aeda, exact six-gate-passed executable installed, rollback verified, all 18 tabs and post-install 27B selector verified; same binary now published |
| Distribution reconstruction and NTFS/FAT32 recovery | Format-2 reconstruction and FAT32 recovery verified; unattended empty-cache installation remains unverified |
| Source/package reorganization | Source-level evidence only; no replacement executable or new frozen acceptance claimed |
| GGUF USB startup (issue #5) | New frozen candidate passed both exact models, both modes, fresh/hot and native delivery; owner USB delivery and isolated public reconstruction verified; issue #5 closed |
| Selected Qwen3.5 27B Heretic IQ3_XXS | Frozen bounded reply and hot reuse passed both modes at 2,048 context; wider coding/agent quality and larger contexts remain open |
| Android and remote phone access | Built/signature evidence is separate from physical pairing and end-to-end remote acceptance |
| Remaining full-spectrum work | All original and additive records stay active; no additional deferrals |

- [ ] Resolve each applicable open requirement using implementation, verification and owner acceptance evidence.
- [ ] Verify any newly compiled executable, including isolated workers and portable relocation, before replacing verified builds.
- [x] Verify corrected frozen GGUF startup and real replies on the reference FAT32 USB for both selected models and both thinking modes (matched candidate evidence).
- [x] Verify reconstructed public distribution with corrected 9c5aeda executable (six native-plus-exit-zero gates).
- [x] Verify owner-authorized 9c5aeda publication (11 verified assets; `d49107d`).
- [ ] Complete outstanding clean-install and device acceptance with actual evidence.
- [ ] Review privacy, licenses, provenance, dependency completeness and final distribution integrity.
- [x] Owner authorization for targeted 9c5aeda publication received.
- [ ] Separate explicit owner authorization for any future final full-product release publication.

See [verification and limitations](docs/development/VERIFICATION.md) and
[roadmap](ROADMAP.md). The historical deadline remains in the originals; it does
not independently authorize publication, scope changes or a false completion claim.

## Issue #13 — native Send repair checkpoint (source on main)

- [x] Verify isolated 27B fresh thinking-on native completion and restart on the 16 GB minimum reference with USB-hosted model, host executable, 2048 context/512 reply tokens. Candidate `5cb7174`; source `0a48e2d`; both validation exits zero. [Ten native run records](docs/benchmarks/native-p0-gguf-20270101.json).
- [x] Preserve the four earlier 7B fresh/long on/off successes on candidate `b72d24a` and corrected inline GUI fresh-off success on `50d9c1a`; do not relabel these as current-candidate tests.
- [x] Publish source-only repair and sanitized evidence; 127/127 source inputs hash-matched, 33 focused tests passed before final candidate. Installed-inference disk floor 100 MiB; RAM guard and build/download/training reserves unchanged.
- [ ] Complete remaining distinct native 27B thinking-off and long history gates, both-model cancellation during loading/summary/generation, follow-up tasks, ordinary USB launch, owner output/restart and memory pressure gates. Reuse matching evidence; do not repeat successful tests without changed input or a distinct objective.
- [ ] Verify meaningful math, coding/website, attachment and artifact workflows, larger contexts and broader agent quality separately; empty-cache peer and physical Android remain open.
- [ ] Separately authorize any replacement of canonical USB or release asset publication after required gates. [Issue #13 remains open](https://github.com/bggg-gizmo/ttv/issues/13).

No new scope deferral; all 1,153 requirements remain binding. The previous 9c5aeda release status below is historical evidence, not evidence that the reported native workflow regression is resolved.

## Historical prepared 9c5aeda review (publication state superseded)

PASS for the targeted reconstructed-distribution gates. Original failed attempts remain in the evidence history. This is an unpublished candidate, not full product acceptance. See [owner review](docs/distribution/RELEASE_REVIEW_9c5aeda.md) and [exact evidence](docs/benchmarks/distribution-9c5aeda.json). Publication still requires explicit owner authorization.


## Authorized 9c5aeda publication

Owner publication approval was received after the standalone 27B thinking validation succeeded with actual exit 0. All six reconstructed-distribution native-plus-process gates pass. All eleven new release assets and unchanged base component references were verified against GitHub SHA-256 digests and sizes. See [publication evidence](docs/benchmarks/publication-9c5aeda.json). Historical assets, original failures and rollback installations remain preserved. Attached candidate review documents retain their pre-publication wording as historical evidence; the current distribution index records verified publication. Empty-cache peer provisioning and broader product requirements are not represented as completed by this update.


## Evidence reuse and genuine open gates

Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.

- [ ] Empty-cache clean peer install/model provisioning, broader install/uninstall and relocation.
- [ ] Representative coding/agent quality, larger contexts and distinct performance tasks.
- [ ] Physical Android pairing/mobile acceptance and remaining full studio/function, privacy, license and regression gates.

No new roadmap deferrals. See [current requirement reconciliation](docs/requirements/EVIDENCE_RECONCILIATION_20270101.md).
