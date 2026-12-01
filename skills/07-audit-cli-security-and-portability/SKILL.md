---
name: 07-audit-cli-security-and-portability
description: Runs deterministic AST and contract hygiene checks on a forged CLI harness to block shell=True injection, raw xml.etree XXE, path traversal, module-level globals, non-UTF-8 I/O, hardcoded secrets, and raw pixel-coordinate GUI clicks, emitting artifacts/07_security_audit.json. Use as Stage 7 of CLI Forge. Do NOT edit failing code directly; hand off to 09-refine-failing-harness.
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Works across Windows 11, macOS, and Linux.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "07-audit"
---

# Audit CLI Security and Portability

Execute the mandatory fail-closed security, OS-portability, and Surface 5 Accessibility AST gate before allowing skill or MCP export.

## Prerequisites

- Generated CLI package exists under `./workspace/harness/src/`.
- `artifacts/02_cli_contract.json` and `artifacts/06_test_plan.json` exist.
- Report schema reference is at [Audit Report Schema](./assets/audit-report.schema.json).

## Procedure

1. Run the deterministic AST auditor across the generated CLI package:

```bash
python scripts/audit_harness.py --contract artifacts/02_cli_contract.json --src-dir ./workspace/harness/src --test-plan artifacts/06_test_plan.json --output artifacts/07_security_audit.json
```

2. Inspect `gate_status` and `summary` in `artifacts/07_security_audit.json`.
3. Evaluate the 14 enforced rules:
   - Security: `forbid_shell_true`, `enforce_defusedxml`, `enforce_realpath_sandbox`, `forbid_hardcoded_secrets`.
   - Portability & State: `forbid_module_globals`, `enforce_utf8_io`, `windows_path_safety`.
   - Contract: `json_stdout_purity`, `exit_code_compliance`, `dry_run_support`.
   - Surface 5 Accessibility (mandatory pass/fail when `source_surface == "accessibility"`): `forbid_pixel_coordinates`, `enforce_accessibility_timeout`, `enforce_permission_preflight`, `enforce_modal_guard`.
4. Route cleanly:
   - If `gate_status == "pass"`: advance to `08-export-agent-skill-and-mcp`.
   - If `gate_status == "fail"`: pass `artifacts/07_security_audit.json` (including `refine_handoff`) to `09-refine-failing-harness`.

## Input and Output Contract

- **Input:** `02_cli_contract.json`, generated `src/` directory, and optional `06_test_plan.json`.
- **Output:** `artifacts/07_security_audit.json` matching [Audit Report Schema](./assets/audit-report.schema.json).

## Worked Example (Good vs. Bad Harness Hygiene)

**Bad (Fails Gate — Exit 1):** Uses `subprocess.run(cmd, shell=True)`, imports `xml.etree.ElementTree`, defines `_SESSION = {}` at module scope, or calls `pyautogui.click(400, 220)`.

**Good (Passes Gate — Exit 0):** Uses `subprocess.run(argv, shell=False)`, `defusedxml`, `HarnessContext` instance state, `encoding="utf-8"`, and semantic UIA/AX selectors with `timeout_ms` and `modal_guard`.

## Gotchas

- **String-regex false positives:** `scripts/audit_harness.py` uses Python's `ast` module so comments and docstrings mentioning `shell=True` do not trigger false failures.
- **Mutable module-level collections:** Assigning `_cache = {}` or `state = []` at module scope fails `forbid_module_globals`; only uppercase immutable constants (`MAX_RETRIES = 3`) are permitted at module top level.

## Verification Checklist

- [ ] `artifacts/07_security_audit.json` parses as valid UTF-8 JSON.
- [ ] When `gate_status == "pass"`, `critical_count == 0` and `high_count == 0`.
- [ ] When `gate_status == "fail"`, `refine_handoff` lists exact `blocking_finding_ids` and `target_files`.

## Fail-Closed Rule

Never modify source code inside Stage 07 and never downgrade a `critical` or `high` finding to force a pass. Emit `gate_status: "fail"` and exit `1`.
