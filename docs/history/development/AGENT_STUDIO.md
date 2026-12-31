# Native Agent Studio — initial file-agent workflow

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> The historical description below was for initial file-agent version. The subsequent actual Coder 3B model-selected command receipt at be75602 passed (108.8s, two events, verified file and grant revoked); commands are separately granted account-level operations, not an OS sandbox. 2d880e2 includes changed-path native controls, attachments/drafts, genuine PDF/source+TXT manual exports and skills. Full PC/browser/visual/semantic interaction, real full-project Git workflow, Harnessman integration and supervisor scope remain unverified; latest provider reasoning callback is connected to ChatPane, not AgentPane. Live steering and resume have bounded evidence. Preserve complete owner agent scope and required permission boundaries; all work is tracked individually.

## Retained original document (historical state where superseded)

Agent Studio adds a native tab alongside all fifteen existing tabs. Select an
installed chat model, write instructions, choose a workspace and explicitly
enable read/list, file creation and/or existing-file edits. Permissions start
unchecked after application restart and agent selection. Save, clone and export
definitions; inspect durable task history from the tab. No phone access needed.

Ask confirms each tool. Task approves the configured file scope for that run
and revokes it after completion. Scoped YOLO uses only the selected workspace
and capabilities, with no per-tool question. Revoke and Cancel block subsequent
dispatches independently of model output. Revocation does not undo completed
writes. There are no shell, deletion, browser, network or desktop tools in this
first version. Those remain open requirements, not implemented controls.

The broker rejects traversal, absolute paths, Windows alternate streams,
reserved device paths and linked/reparse paths. TTV's private state is protected
even if it lies inside the selected workspace. Existing-file editing requires
its own checkbox. Reads are limited to 128 KiB, writes to 256 KiB, listings to
200 entries, and model rounds to at most twelve. This is not an OS sandbox;
protection from hostile external processes racing filesystem changes remains
outside this initial broker's verified boundary.

The model uses a bounded JSON tool protocol; only the enumerated tools reach
the broker. File contents and model text cannot grant capabilities. Unknown or
invalid tools produce actual failure feedback, and no code is evaluated in the
application process. Exact selected models use the existing CPU backend and
shared render lock. Models are not kept loaded between rounds.

Task records live under the private studio `agents/tasks` directory. They save
the request before dispatch and each model/tool outcome. A model answer is
recorded as `answered`, not independently verified. Optional output filename
and required text checks read the actual file through the broker. These checks
require read permission and obey Ask mode; they establish only their stated
criteria, not website correctness or full task acceptance.

Source tests cover traversal, edit restrictions, unknown tools, Ask/grant
separation, revocation at approval time, actual file dispatch, durable receipts
and rejection of a false model completion claim. Actual Qwen 1.5B CPU inference
created a file containing exactly `AGENT_CPU_OK`. A real coding-model website
probe is tracked by the development journal; inspect its outcome before claiming
success. Frozen GUI agent acceptance is still open.

The Coder 3B probe subsequently passed: 844-byte HTML/CSS/JavaScript counter site,
actual file contents inspected and file checks passed. Browser execution remains
unverified. Six focused native/instruction tests passed after the full integration
suite (280 run, 278 passed, 2 asset skips). Operator instruction files reuse the
existing PersonaLibrary convention; cloned agents preserve both files.

Harnessman PR 5 was rechecked: its branch still points to the audited
`4d38751d360280108fa952a8e3713b54993ed884` commit. Reuse analysis remains in
`HARNESSMAN_REUSE_AUDIT.md`; no unlicensed upstream source was copied. This
TTV-owned broker provides the narrower revocation/scoping boundary needed by
the native workflow. Broader integration and licensing remain open.
