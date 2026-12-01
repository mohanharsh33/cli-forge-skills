---
name: 05-build-stateful-repl-and-dryrun
description: Adds Context-scoped interactive REPL mode, atomic JSON session persistence, undo/redo transaction journaling, automatic rollback snapshots for destructive commands, and Surface 5 window-focus guards to the CLI harness. Use as Stage 5 of CLI Forge. Do NOT introduce module-level globals; keep all state inside HarnessContext.
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Works across Windows 11, macOS, and Linux.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "05-state"
---

# Build Stateful REPL and Dry-Run

Implement Context-scoped `repl.py`, atomic `journal.py`, rollback snapshots, and window-focus guards per [Transaction Journal Spec](./references/transaction-journal-spec.md).

## Fail-Closed Rule

If a destructive command cannot write its rollback backup snapshot, abort before mutating the target and return `PermissionFailure` (exit `4`).
