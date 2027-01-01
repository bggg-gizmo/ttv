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
| Reference USB binary | 904132b, separate exact identity/evidence retained |
| Distribution reconstruction and NTFS/FAT32 recovery | Recorded receipts retained; unattended empty-cache installation remains unverified |
| Source/package reorganization | Source-level evidence only; no replacement executable or new frozen acceptance claimed |
| GGUF USB startup (issue #5) | Source fix and actual Qwen 7B USB completion verified; new frozen EXE and reconstructed-distribution acceptance remain open |
| Selected Qwen3.5 27B Heretic IQ3_XXS | Actual source startup and native selection verified; generation stopped by reference-PC memory guard, inference/hot reply and packaged acceptance remain open |
| Android and remote phone access | Built/signature evidence is separate from physical pairing and end-to-end remote acceptance |
| Remaining full-spectrum work | All original and additive records stay active; no additional deferrals |

- [ ] Resolve each applicable open requirement using implementation, verification and owner acceptance evidence.
- [ ] Verify any newly compiled executable, including isolated workers and portable relocation, before replacing verified builds.
- [ ] Verify the corrected frozen GGUF startup on the reference FAT32 USB and the reconstructed public distribution using the exact Qwen 7B model, including slow loading, cancellation and startup diagnostics.
- [ ] Complete outstanding clean-install and device acceptance with actual evidence.
- [ ] Review privacy, licenses, provenance, dependency completeness and final distribution integrity.
- [ ] Obtain explicit owner authorization for a new final release publication.

See [verification and limitations](docs/development/VERIFICATION.md) and
[roadmap](ROADMAP.md). The historical deadline remains in the originals; it does
not independently authorize publication, scope changes or a false completion claim.
