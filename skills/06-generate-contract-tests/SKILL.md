---
name: 06-generate-contract-tests
description: Generates unit and end-to-end contract tests for the forged CLI harness and runs scripts/verify_json_purity.py to verify strict --json stdout purity, exit code semantics, dry-run isolation, and real backend outputs. Use as Stage 6 of CLI Forge. Do NOT mock away real backend outputs in E2E tests.
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Works across Windows 11, macOS, and Linux.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "06-verify"
---

# Generate Contract Tests

Run `python scripts/verify_json_purity.py --contract artifacts/02_cli_contract.json --src-dir ./workspace/harness/src --output artifacts/06_test_plan.json` and `unittest discover`.

## Fail-Closed Rule

If any command leaks non-JSON output to `stdout` when `--json` is set, exit non-zero and route `artifacts/06_test_plan.json` to `09-refine-failing-harness`.
