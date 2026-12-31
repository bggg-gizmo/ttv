# Windows support scripts

The public source and full-build launchers remain at the repository root:
`run_windows.cmd` and `build_windows.cmd`. Portable installation/restore/uninstall
commands remain in [portable](../portable/).

- `BGGremlin-TTV-FULL-OFFLINE-RECOVERY-v6.cmd`: retained recovery for an already
  prepared voice build, with package-aware source discovery and analysis paths.
  It is not the current full-suite release builder and must not run under the
  constrained storage budget without calculating its complete peak space.
- `BGGremlin-TTV-CLEAN-OLD-ENVIRONMENTS.cmd`: existing explicit-preview maintenance
  helper. Its checksummed embedded payload is preserved. Do not run it as part of
  development or source-layout verification.
- `BGGremlin-TTV-UNINSTALL.cmd`: preserved legacy per-user storage removal workflow.
  The [portable uninstaller](../portable/Uninstall-TTV.ps1) is a separate workflow.

Relocation does not authorize cleanup. Preserve user assets, untracked files,
models, runtimes, archives and journals, and never delete through reparse points.
