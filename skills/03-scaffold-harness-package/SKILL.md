---
name: 03-scaffold-harness-package
description: Generates a PEP 420 Python CLI package skeleton from a validated artifacts/02_cli_contract.json with Context-isolated state, UTF-8 Windows 11 I/O safety, strict JSON stdout envelopes, and pyproject.toml entry points. Use as Stage 3 of CLI Forge. Do NOT implement live backend calls or fake stubs; use 04-implement-backend-adapter next.
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Works across Windows 11, macOS, and Linux.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "03-scaffold"
---

# Scaffold Harness Package

Run `python scripts/scaffold_cli.py --contract artifacts/02_cli_contract.json --output-dir ./workspace/harness --manifest artifacts/03_scaffold_manifest.json` following [Context State Pattern](./references/context-state-pattern.md).

## Fail-Closed Rule

If `02_cli_contract.json` is invalid or `--output-dir` is non-empty without `--force`, halt with exit code `2`.
