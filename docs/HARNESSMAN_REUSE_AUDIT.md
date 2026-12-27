# Harnessman source audit and reuse decisions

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
