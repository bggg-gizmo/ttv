# Harnessman source audit and reuse decisions

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Preserve complete owner-authorized reuse/integration scope from the original 91-section master and current AGENTS/owner requirements. Initial TTV broker and actual model-selected command are new evidence, not proof Harnessman/K0B0L components were imported or full integration complete. Actual compatibility, license and scoped permission boundary remain essential. No duplication or invented reuse claim.

## Retained original document (historical state where superseded)

## Owner authorization clarification

The owner identifies as the developer of Harnessman and co-developer of K0B0L,
and expressly authorizes reuse/adaptation/forking of both for TTV. The owner also
confirms the lead K0B0L developer's permission. This resolves the earlier owner
authorization question; do not repeatedly reopen it without contradictory
evidence. Preserve source provenance, upstream attribution and third-party
notices. The K0B0L README was checked for terms once during this continuation;
no license/permission keyword section was returned by that read. This does not
negate the owner's explicit authorization. Original repositories remain read
only unless separately authorized. Historical uncertainty below is superseded
by this clarification for owner-authorized reuse.

Read-only GitHub audit on 2026-12-27: child draft PR 5 remains open against
`integration/k0b0l` at `4d38751d360280108fa952a8e3713b54993ed884`, branch
`feature/cpu-local-multimodal-agents`. Historical tests are not TTV evidence.
No Harnessman code has been copied into TTV.

| Requirement | Inspected source | Decision and remaining work |
| --- | --- | --- |
| M43/M54 lifecycle | `llama_server.py`, `local_swarm.py` | Adaptation candidate: alias/endpoint checks, leases, RAM admission, owned processes. Reconcile TTV auth and shards. |
| M16/M43/M51 tools/modes | `agent_tools.py`, `k0b0l_bridge.py` | Interface reuse candidate: dispatch depends on `rt_harness.tools`/`ChatSession`; grants enforced outside model prose. Scripts explicitly not sandboxed. Needs revocable scopes and acceptance tests. |
| M53/M54 scheduling | `local_swarm.py` | Adaptation candidate: local GGUF registry, dependency/cycle checks, bounded scheduling. TTV integration unverified. |
| M45 transcript integrity | `tokenize_me.py` | Interface candidate: opt-in SQLite integrity/search/append-only records. Distinct from factual verification. |
| M19/M36/M45 recovery | `project_continuity.py` | Adaptation candidate: fsync submitted turns before dispatch, append outcomes, bounded handoffs. Needs native UI/context adapter. |
| M46 laboratory | `stunt_man.py` | Reviewed original/source/output guards, native quantize and metadata commands, temporary output validation, hashes and runtime instruction versions. Adaptation candidate; real native conversions and merge/training remain unverified. |
| M51 execution modes | `approval.py` | Ask/Task/YOLO policy is browser-specific; STOP is checked after approval. Sensitive-action detection uses a heuristic, not a comprehensive permission boundary. Reuse interface concepts with TTV's independently scoped broker. |
| M76 development receipts | TTV `execution_journal.py` | Narrow local addition: operation starts, exits, output hashes, unfinished records. Does not replace transcript continuity. |

No top-level LICENSE appeared in the inspected integration root; child LICENSE
fetch returned no text. Redistribution remains unresolved. Inspect individual
and upstream K0B0L provenance before copying into public TTV. Tkinter requires Qt
adaptation. Both apps must stay independently installable.

Sources: [PR 5](https://github.com/bggg-gizmo/Harnessman-dev/pull/5),
[tree](https://github.com/bggg-gizmo/Harnessman-dev/tree/4d38751d360280108fa952a8e3713b54993ed884/harnessman).

Upstream K0B0L repository metadata also reports no detected license. That is
additional reason to inspect source notices and obtain a clear redistribution
basis before vendoring; repository visibility alone is insufficient.

Next: inspect tests and upstream license notices; select
a versioned integration boundary and verify with actual TTV models. This audit
is partial. Harnessman remains unmodified.
