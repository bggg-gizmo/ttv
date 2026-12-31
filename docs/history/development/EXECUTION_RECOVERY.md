# Deterministic development recovery

Current December 30 integration: see DEVELOPMENT_CHECKPOINT.md first. 29 focused changed-path tests pass; actual coding-delivery workflow and new frozen delivery remain pending matched receipts. Frozen trained-adapter selection/generation 44117a8c088b4354936f617d48ff293c succeeded; full training baseline evidence is separate. Qwen3.5-27B variant pinned, acquisition NOT started; recover storage path before downloads. No new roadmap authorization.

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Current latest supplied Codex transcript includes completed focused hat and reported head image, reported training test before usage restriction. Recover original local journals, raw weight/checkpoint/reload evidence and actual USB identity, not duplicate operations. Do not treat historical queued/running labels as live status. Use authorized actions with resource ownership, no competing heavy inference.

## Retained original document (historical state where superseded)

Use for authorized development commands:

```powershell
.venv\Scripts\python.exe tools\journal_run.py --requirement M76 --label focused-tests -- .venv\Scripts\python.exe tools\run_isolated_tests.py tests.test_execution_journal
```

Private receipts are under `.private/development-journal`. SQLite transactions
with full synchronization commit starts before dispatch, then child PID,
completion time, exit code and optional artifact sizes/SHA-256 hashes. An atomic
`checkpoint.json` follows completion. Reopen the database to inspect RUNNING
records left by a terminated monitor as incomplete. Never infer success or
automatically adopt/kill old PIDs. Regenerate using `ExecutionJournal.snapshot`.

Use `--artifact path` for expected outputs and `--timeout seconds`. Missing
outputs fail receipts even after exit 0. Commands use argument arrays, no shell.
The runner grants no permissions. Receipts store a command digest, no raw
arguments/environment. Labels/output can contain private data: exclude the
entire journal from Git/releases and keep credentials out of labels.

Tests cover real subprocess failures/timeouts, missing outputs, artifact hashes,
reopen persistence and unfinished-operation recovery. App-job integration,
resource sampling, retention and agent recovery remain open under M76.

`tools/finish_development_verification.py` resumes the already authorized FLUX
reference-edit operation by its journal label, then builds and verifies a
development executable and archives committed source. Run from CMD with explicit
`--portable` and `--base` paths. It aborts on failure and leaves receipts private.
The USB status is `verification/development-verification-latest.json`; a missing
status or RUNNING receipt is incomplete work, never proof of success. Visual
output inspection remains a separate acceptance step. Do not launch duplicates.
