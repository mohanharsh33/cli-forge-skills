---
name: 09-refine-failing-harness
description: Performs diff-scoped surgical fixes on failing commands, stdout purity leaks, or AST security findings reported in artifacts/06_test_plan.json or artifacts/07_security_audit.json without regenerating passing modules. Use as Stage 9 recovery in CLI Forge. Do NOT exceed 3 retry iterations or touch files outside refine_handoff.target_files.
license: MIT
compatibility: Works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "09-refine"
---

# Refine Failing Harness

Apply minimal, surgical, diff-scoped patches to resolve exact blocking findings from Stages 06 or 07 without rewriting healthy code.

## Prerequisites

- Failing `artifacts/06_test_plan.json` or `artifacts/07_security_audit.json` exists.
- Retry counter in `artifacts/00_pipeline_state.json` is strictly less than `3`.
- Patch recipes loaded from [Failure Triage Matrix](./references/failure-triage-matrix.md).

## Procedure

1. Read `refine_handoff.blocking_finding_ids` and `refine_handoff.target_files` from `artifacts/07_security_audit.json` (or failing command entries from `artifacts/06_test_plan.json`).
2. Restrict all edits strictly to the listed `target_files` using the minimal fixes in [Failure Triage Matrix](./references/failure-triage-matrix.md).
3. Run `python -m compileall -q ./workspace/harness/src` to confirm zero syntax errors.
4. Write `artifacts/09_patch_report.json` recording `iteration`, `resolved_finding_ids`, and `modified_files`.
5. Hand control back to `00-orchestrate-cli-forge` to re-run Stages 06 (`verify_json_purity.py`) and 07 (`audit_harness.py`).

## Input and Output Contract

- **Input:** Failing `06_test_plan.json` or `07_security_audit.json`.
- **Output:** Patched target files + `artifacts/09_patch_report.json`.

## Worked Example (Good vs. Bad Refinement)

**Bad (Destructive Rewrite):** Re-runs Stage 03 with `--force` and regenerates the whole repo, wiping out working adapters.

**Good (Surgical Diff):** Reads `F-001` (`forbid_shell_true` at `adapters.py:42`), replaces `subprocess.run(cmd, shell=True)` with `subprocess.run(argv, shell=False)`, leaves all other files untouched, and re-runs Stages 06 & 07.

## Gotchas

- **Masking failures instead of fixing them:** Never weaken tests or skip audit rules to force a pass.
- **Retry exhaustion:** If `iteration == 3` still fails Stage 07, halt immediately and escalate the remaining finding IDs to the user.

## Verification Checklist

- [ ] Only files listed in `refine_handoff.target_files` were modified.
- [ ] `python -m compileall -q` exits `0` on the patched `src/` directory.
- [ ] `artifacts/09_patch_report.json` logs every addressed finding ID.

## Fail-Closed Rule

If `retry_count >= 3` or a finding requires missing external credentials/OS permissions, halt immediately, do not edit files further, and present the exact blocking findings to the user.
