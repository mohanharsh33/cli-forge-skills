---
name: 02-design-command-contract
description: Translates artifacts/01_surface_map.json into a strict, machine-validated artifacts/02_cli_contract.json locking noun-verb command grammar, Context-isolated state, JSON stdout envelopes, exit codes, security invariants, and Surface 5 semantic UI selectors. Use before scaffolding CLI code. Do NOT write Python source files; use 03-scaffold-harness-package next.
license: MIT
compatibility: Requires Python 3.12+ (standard library only).
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "02-design"
---

# Design Command Contract

Design and lock `artifacts/02_cli_contract.json` against [CLI Contract Schema](./assets/cli-contract.schema.json) before scaffolding any code.

## Procedure

1. Map capabilities in `artifacts/01_surface_map.json` into unique kebab-case `(group, action)` commands.
2. Lock `allow_module_globals: false`, all 5 `security_invariants: true`, and exit codes `0/2/3/4/5/6`.
3. For Surface 5 (`accessibility`) commands, enforce `dry_run_behavior: "resolve_only"`, `modal_guard: true`, `permission_preflight_required: true`, and zero pixel coordinates.
4. Run `python scripts/validate_contract.py --contract artifacts/02_cli_contract.json --surface-map artifacts/01_surface_map.json`.

## Fail-Closed Rule

If `scripts/validate_contract.py` exits non-zero, halt and fix every reported path before proceeding to Stage 03.
