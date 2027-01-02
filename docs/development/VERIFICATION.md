# Verification and limitations

## Current verification baseline — January 1, 2027

Current public executable and owner USB: `9c5aeda`, 94,821,627 bytes, SHA-256 `20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`. Owner-authorized publication recorded at `d49107d`. The historical `727a055` and `904132b` artifacts remain preserved; base runtime `904132b` unchanged. Six owner USB and six reconstructed native-plus-process gates passed, 35 application and 32 targeted distribution tests passed, all 11 new public assets verified. Issue #5 closed. Empty-cache peer installation/model provisioning, broader coding/agent quality, larger contexts and physical Android acceptance remain open; no full-product acceptance inferred.

[Owner USB frozen](../benchmarks/dual-model-frozen-20261231.json), [delivery](../benchmarks/owner-usb-delivery-9c5aeda-20261231.json), [reconstructed distribution](../benchmarks/distribution-9c5aeda.json) and [publication](../benchmarks/publication-9c5aeda.json) are cumulative.

| Exact mode | Owner USB fresh load / total / hot (s) | Reconstructed fresh load / total / hot (s) |
| --- | --- | --- |
| 7B normal | 143.000 / 144.531 / 0.391 | 146.938 / 148.781 / 0.484 |
| 7B no-think | 5.438 / 7.000 / 0.375 | 11.547 / 13.781 / 0.688 |
| 27B thinking | 12.422 / 90.719 / 76.719 | 352.406 / 427.375 / 74.500 |
| 27B no-think | 14.579 / 24.625 / 6.406 | 21.125 / 29.422 / 6.515 |

The earlier memory-guard cancellations and native-only 27B result without captured exit remain historical, while the January 1 standalone run passed with actual exit 0. Do not repeat successful 7B/27B smoke tests without changed inputs or a distinct documented test objective. Match executable/source, backend, model shards, context, thinking profile, environment and acceptance scope; reuse matching evidence. New process is not controlled cold OS cache.

## Historical chronology (older current/pending wording describes its original checkpoint only)

The repository organization is a **source change**. Published executable 727a055
and reference USB executable 904132b retain their original identities, manifests
and verification receipts. No replacement executable, model download, runtime
copy or distribution reconstruction is performed for this migration.

## Current source checks

- Python syntax and qualified package imports, including dynamic imports.
- Shared resource/worker locations independent of current working directory.
- Real source desktop startup through `main.py --ttv-layout-check`, with all
  18 studios, installed LoRA discovery, default-off phone access and contextual
  sidebar controls checked. Installed metadata is read from USB; inference is
  not repeated.
- Targeted isolated-worker CLI/protocol startup and packaging module/package flags.
- Existing regressions in separate test-module processes to isolate Qt lifetimes.
- Original-document hashes, complete requirement IDs and reference resolution.
- Current documentation links, sponsorship preservation and distribution references.
- Published executable integrity against its unchanged distribution manifest.

The machine-readable [organization receipt](../benchmarks/repository-organization.json)
records actual final counts, checks and limitations. Private logs, settings paths
and user data are excluded from that receipt.

## Preserved evidence

- [Published packaged workflows](../benchmarks/new-studios-727a055.json).
- [Reference USB packaged workflows](../benchmarks/new-studios-904132b.json).
- [Training lifecycle](../benchmarks/training-lifecycle-908eb22.json).
- [Distribution reconstruction](../benchmarks/distribution-reconstruction-727a055.json).
- [Bootstrap recovery](../benchmarks/bootstrap-recovery-20261231.json).

These reports remain unchanged and apply to the builds/configurations they name.
They do not verify a new executable compiled from the reorganized source.

## Explicit limits

A new frozen build and its isolated workers still require packaged verification
before delivery. Under the current storage constraints, duplicating a complete
runtime to stage that build is outside this organization round; the verified
installation and distribution cache are preserved.

The initial combined regression process exited with a native access violation
before producing a final summary. That run is not counted as passing. Regression
modules are checked in separate processes and their results recorded individually.
No new model inference, training lifecycle, benchmark or full restoration campaign
is claimed. Fully unattended empty-cache installation and physical Android/remote
pairing remain distinct outstanding acceptance checks.

The registries retain historical fine-grained statuses. Source organization does
not reconcile all product acceptance gaps or authorize additional roadmap deferrals.

## December 31 GGUF startup regression (issue #5)

A working 7B portable model was reported timing out after publication on the
reference PC. The actual local USB executable was identified as the owner-only
8451335 development build, not the downloadable 727a055 executable. The
904132b rollback and active USB executable were independently hashed and their
embedded GGUF startup/model selection functions compared; the loader logic was
unchanged apart from package-qualified imports.

The original USB model took 143.297 seconds and 1,224 health checks to become
ready with the original CPU backend and 8,192-token context. It generated a
valid reply when allowed to finish. Existing C: copies of all three model shards
were independently SHA-256 matched to the USB files; the same executable,
settings and prompt reached readiness in 16.656 seconds and generated again.
This isolates the readiness-limit defect on the reference PC, not a proven
regression for every public installation. OS cache state was not controlled.

The targeted source fix replaces retry counts with a bounded monotonic deadline,
reports elapsed loading and actual health status, preserves cancellation and
process ownership, and retains a bounded, redacted, startup-only diagnostic log.
The real patched source completed Qwen 7B on USB with the same 8,192 context:
120.218 seconds backend start, 121.875 seconds total, nonempty generated reply,
and private startup log present. Twenty-two focused tests passed, including a
simulated load exceeding 143 seconds, timeout, cancellation, early exit,
log redaction/retention, existing resource checks, session reuse, reasoning,
continuation, chat delivery and agent budgets. See the [matched evidence receipt](../benchmarks/gguf-usb-load-regression-20261231.json).

**Release boundary:** This is source and real reference-PC inference evidence,
not a newly packaged/frozen EXE acceptance or public release update. The
existing USB and published executables remain unchanged. Verify a newly
packaged build with the exact 7B model on USB and the reconstructed portable
distribution before publishing or declaring the issue resolved in a release.

## Historical fresh and hot model startup baseline; selected 27B (December 31)

The source-only startup and cancelled reply below preceded the completed frozen and reconstructed inference gates; the unverified hot-reply status is superseded.

The 7B follow-up used the same owned CPU backend within a single turn, the same
USB shards, 8,192-token context and identical short prompts. Fresh process:
143.531 seconds backend start, 145.125 seconds total. Hot reuse: 0 seconds
reported backend start and 0.468 seconds total, including 35 cached prompt
tokens. Both produced nonempty replies; the exact process ID was reused and
closed after the turn. OS cache state was not controlled; do not present this
as a reboot-controlled cold benchmark or as a guarantee for unrelated prompts.

The selected Qwen3.5 27B Uncensored Heretic IQ3_XXS is registered in seven
native FAT32 shards; the existing verified acquisition/tensor receipt is
preserved. Real patched source startup succeeded on the minimum reference PC
at 2,048 context in 668.891 seconds (3,145 health checks, 787-second allowance).
TTV prepared the prompt, began generation, and the test cancelled its own
backend when physical memory remained under 768 MiB for over 10 seconds
(minimum 439,013,376 bytes; 691.594 seconds elapsed). This is a successful
startup milestone, **not completed inference or coding/agent quality acceptance**.
A 27B hot reply baseline remains unverified. Do not repeat the heavy test under
identical pressure merely to improve the label.

Actual native source selectors in GGUF Chat, Personas and Agent Studio expose
the exact installed model. Explicitly selecting it applies its adjustable
2,048-context / 512-reply starting defaults, while programmatic restoration
preserves saved settings and manual changes remain possible. Eight targeted
unit tests passed and the actual offscreen native selectors passed; permissions
and phone remain off. See [27B startup receipt](../benchmarks/qwen27-heretic-startup-20261231.json).
No change to the model weights, no fresh download, no frozen/public acceptance,
and no new roadmap deferral. Further memory-fit and meaningful inference
verification remains required on the binding reference hardware.


## Final frozen dual-model acceptance candidate (December 31)

The owner required completed replies from both exact models, with thinking on
and off, before local USB delivery. All six gates passed on executable SHA-256
`20155deb720af9c12418a87eeb145e543ae3b8b6452b79820105f98d90594b47`
(94,821,627 bytes): both native selector checks and four paired inference modes.
Each mode produced fresh and hot replies, persisted an additional real chat
reply, and rendered the actual answer plus separately supplied reasoning where
present in native ChatPane. All owned backends closed. Thirty-five focused
regression tests passed; see [full frozen evidence](../benchmarks/dual-model-frozen-20261231.json).

| Mode | Fresh-process load | Fresh total | Hot total |
| --- | ---: | ---: | ---: |
| Qwen 7B normal | 143.000 s | 144.531 s | 0.391 s |
| Qwen 7B no-think | 5.438 s | 7.000 s | 0.375 s |
| Qwen 27B thinking | 12.422 s | 90.719 s | 76.719 s |
| Qwen 27B no-think | 14.579 s | 24.625 s | 6.406 s |

No OS cache flush or reboot was performed; later short fresh-process loads
benefited from previously read data and are not controlled cold-boot times.
The earlier 27B 668.891-second startup and 7B slow USB baseline remain
preserved. The 27B lower-memory CPU profile (32-token batch/microbatch,
no repacking, exact unchanged model) and sufficient available RAM allowed
inference without triggering the memory guard. The 27B reserves half the
configured reply allowance for final-answer capacity and preserves
model-provided reasoning. Stream rate now measures from the first actual
generated token (reasoning or answer), not from the first final-answer token.
No general coding, large-context or agent-quality acceptance is claimed.

The shared GGUF Chat/Personas workspace now has a visible primary conversation
pane, default 50/50 conversation/reasoning split when reasoning is present,
compact default 85% user-adjustable 70–150% component scale, collapsed idle
diagnostics and accessible original actions. On the reference 125% display scale,
the default 1200x760 window was inspected using a non-private sample:
7B history height was 356 logical pixels and the 27B split was 193/191.
Saved Thinking and display-only Show reasoning controls are in the contextual
sidebar. Standalone /think and /no_think change the conversation default;
with a message the command overrides that reply only. Unrelated commands
are not declared implemented.

Published distribution remains unchanged. A separate owner-local USB delivery
receipt identifies the installed executable; no public release approval is implied.

## Owner USB delivery completed (December 31, PST)

The exact dual-model candidate from source `9c5aeda57bb6ddad1d4753afd6b5fe03052a6089` was installed on the reference USB after verifying all six gates. The
previous executable and every changed runtime-overlay file were backed up and
SHA-256 verified before replacement. Installed EXE matches the candidate hash
and length; 11 source/manifest-only overlay files were verified. Model shards,
native dependencies, user data and public release assets remain unchanged.
The actual newly installed canonical EXE subsequently passed all 18 native
studio layout checks and 27B native selection. See the [owner delivery receipt](../benchmarks/owner-usb-delivery-9c5aeda-20261231.json).
This is owner-only verified delivery, not a public release or complete
full-spectrum product acceptance.

## Historical prepared 9c5aeda public distribution review (publication state superseded)

PASS for the targeted reconstructed-distribution gates. Original failed attempts remain in the evidence history. This is an unpublished candidate, not full product acceptance. See [owner review](../distribution/RELEASE_REVIEW_9c5aeda.md) and [exact evidence](../benchmarks/distribution-9c5aeda.json). Publication still requires explicit owner authorization.


## Authorized 9c5aeda publication

Owner publication approval was received after the standalone 27B thinking validation succeeded with actual exit 0. All six reconstructed-distribution native-plus-process gates pass. All eleven new release assets and unchanged base component references were verified against GitHub SHA-256 digests and sizes. See [publication evidence](../benchmarks/publication-9c5aeda.json). Historical assets, original failures and rollback installations remain preserved. Attached candidate review documents retain their pre-publication wording as historical evidence; the current distribution index records verified publication. Empty-cache peer provisioning and broader product requirements are not represented as completed by this update.


## Owner live GGUF regression — January 1, 2027

Ordinary desktop loading and cancellation failed owner verification after publication, including the 7B workflow. The exact pre-push 904132b and installed 9c5aeda executables were inspected. Nine focused source tests pass for the polling/cancellation-feedback changes; a separate repair executable is staged. These are not proof that the underlying load stall or packaged cancellation is fixed. Preserve the prior bounded receipts, keep this live regression open, and do not restart or stop owner tests without explicit instruction. USB launch, the owner’s C: output choice, and default-off remote access remain binding. See [regression record](../benchmarks/owner-live-gguf-regression-20270101.json).

## January 1 evening — ordinary native GGUF Send repair (issue #13)

Source checkpoint `0a48e2d`, isolated frozen candidate SHA-256 `5cb7174f13b47bb2f46a7378c90564269299c4268aa1af797fa5ebe5572984e2` (118,823,359 bytes; 127/127 verified source inputs; 33 focused checks passed). [Sanitized ten-case evidence, including failures](../benchmarks/native-p0-gguf-20270101.json).

| Candidate | Native gate | Result |
| --- | --- | --- |
| 7c15431 | 7B fresh thinking off | Inference and saved output succeeded; harness export-name assertion failed |
| b72d24a | 7B fresh/long, thinking on/off | Four native plus restart passes; bounded synthetic long-history compaction |
| 50d9c1a | 7B fresh thinking off | Inline transcript final visible; composer empty; Idle; owner witnessed pass |
| 50d9c1a | 27B fresh thinking on | Two RAM-guard aborts after successful load; distinct memory availability |
| 50d9c1a | 27B fresh thinking on | Previous 2 GiB inference disk reserve prevented generation; not RAM failure |
| 5cb7174 | 27B fresh thinking on, standalone | PASS, native gate and restart both exit 0; actual reasoning/answer, host export and persistence |

Minimum reference i5-1035G1 4C/8T, 16 GB, CPU-only; seven exact Qwen3.5 Heretic IQ3_XXS USB shards; 2048 context, 512 reply budget, batch/ubatch 32, no repack, 6 CPU threads; local authenticated loopback inference. Observed native metrics: 80.172 s backend startup, 0.063 s context preparation, 33.093 s first reasoning, 434.0 s first final text, 526.672 s total (533.375 s native elapsed), 267 completion tokens, 0.64 streamed tokens/s, peak worker working set 11,562,807,296 bytes and peak commit 1,526,337,536 bytes. Max GUI tick gap 0.297 s. Actual final 46 chars, reasoning 903 chars; viewport visible, composer empty, Idle, zero pending, matching host JSON/TXT and lock released. Restart preference check PASS; worker exit code 1 recorded separately, no unexpected cleanup. Phone access disabled, no idle listeners. Fresh means new backend, not controlled cold OS cache. Owner observation after closing desktop ChatGPT: roughly 11 GB available, dropping to roughly 9 GB before model load, distinct from instrumented measurements.

Storage policy: 100 MiB hard floor for installed inference only, exact per-drive bytes; original sustained-low-RAM guard (768 MiB for 10 s), acquisition/build/download/training reserves retained. Owner-approved byte-identical duplicate model shards removed only from host after USB hash matches. No downloads or canonical installation changes. Host execution with USB-hosted weights, synthetic test history; actual USB launcher, exact owner profile, remaining 27B thinking-off/long gates, both-model cancellation phases and meaningful workload acceptance are still open. Earlier outcomes and screenshots remain separate by candidate hash. No claim of final issue resolution or new binary publication.
