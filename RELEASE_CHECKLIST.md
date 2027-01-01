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
| Published binary | 727a055, exact manifest and packaged evidence retained |
| Historical reference USB binary | 904132b, separate exact identity/evidence retained |
| Current owner USB binary | 9c5aeda, exact six-gate-passed executable installed, rollback verified, all 18 tabs and post-install 27B selector verified; no public release update |
| Distribution reconstruction and NTFS/FAT32 recovery | Recorded receipts retained; unattended empty-cache installation remains unverified |
| Source/package reorganization | Source-level evidence only; no replacement executable or new frozen acceptance claimed |
| GGUF USB startup (issue #5) | New frozen candidate passed both exact models, both modes, fresh/hot and native delivery; owner USB delivery verified; public reconstruction remains separate |
| Selected Qwen3.5 27B Heretic IQ3_XXS | Frozen bounded reply and hot reuse passed both modes at 2,048 context; wider coding/agent quality and larger contexts remain open |
| Android and remote phone access | Built/signature evidence is separate from physical pairing and end-to-end remote acceptance |
| Remaining full-spectrum work | All original and additive records stay active; no additional deferrals |

- [ ] Resolve each applicable open requirement using implementation, verification and owner acceptance evidence.
- [ ] Verify any newly compiled executable, including isolated workers and portable relocation, before replacing verified builds.
- [x] Verify corrected frozen GGUF startup and real replies on the reference FAT32 USB for both selected models and both thinking modes (matched candidate evidence).
- [ ] Verify reconstructed public distribution with the corrected executable before separately authorized publication.
- [ ] Complete outstanding clean-install and device acceptance with actual evidence.
- [ ] Review privacy, licenses, provenance, dependency completeness and final distribution integrity.
- [ ] Obtain explicit owner authorization for a new final release publication.

See [verification and limitations](docs/development/VERIFICATION.md) and
[roadmap](ROADMAP.md). The historical deadline remains in the originals; it does
not independently authorize publication, scope changes or a false completion claim.

## Prepared 9c5aeda public distribution review

PASS for the targeted reconstructed-distribution gates. Original failed attempts remain in the evidence history. This is an unpublished candidate, not full product acceptance. See [owner review](docs/distribution/RELEASE_REVIEW_9c5aeda.md) and [exact evidence](docs/benchmarks/distribution-9c5aeda.json). Publication still requires explicit owner authorization.


## Authorized 9c5aeda publication

Owner publication approval was received after the standalone 27B thinking validation succeeded with actual exit 0. All six reconstructed-distribution native-plus-process gates pass. All eleven new release assets and unchanged base component references were verified against GitHub SHA-256 digests and sizes. See [publication evidence](docs/benchmarks/publication-9c5aeda.json). Historical assets, original failures and rollback installations remain preserved. Attached candidate review documents retain their pre-publication wording as historical evidence; the current distribution index records verified publication. Empty-cache peer provisioning and broader product requirements are not represented as completed by this update.
