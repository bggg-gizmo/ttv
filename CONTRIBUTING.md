# Contributing to TTV

Start with [architecture](docs/architecture/README.md), the applicable
[requirements](docs/requirements/README.md) and [development commands](docs/development/README.md).
Use Python 3.11 x64 and the existing environment. Keep changes focused and retain
Windows CPU, offline and FAT32 compatibility. Do not remove functionality, model
compatibility or user controls to simplify a change.

Run targeted regressions with `tools/run_isolated_tests.py` and check package
references with `tools/verify_source_layout.py`. Report which checks are source,
fixtures, actual inference or frozen executable checks. Preserve original evidence;
do not change recorded hashes to imply new verification. Use the local CMD build
workflow and existing BGGG icon if a new executable is needed. GitHub Actions is
disabled and must remain so without owner approval.

Use `git mv` for tracked relocation, update imports/resources/tools/docs, and run
`git diff --check`. Preserve active requirement IDs and descriptions; use history
for rollback instead of copying runtimes/models. Check storage before substantial
operations and keep at least 2 GiB free on both system and portable drives.

Do not commit credentials, private journals, personal/network configuration, chats,
user content, model weights or new large binaries. Keep third-party licensing and
adaptation provenance intact. Include the problem, behavior change, relevant test
evidence and limitations in contributions. Owner acceptance and deferrals require
an explicit owner decision.
