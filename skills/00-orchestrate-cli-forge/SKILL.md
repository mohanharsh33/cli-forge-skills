---
name: 00-orchestrate-cli-forge
description: Orchestrates the end-to-end 9-stage CLI Forge pipeline to convert any repository, binary, local IPC daemon, OpenAPI service, or desktop GUI into a sandboxed agent-native CLI, portable skill, and MCP server. Use when starting or resuming a full harness build. Do NOT write backend code or AST audits directly; delegate to Stages 01 through 09.
license: MIT
compatibility: Works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "00-orchestrate"
---

# Orchestrate CLI Forge

Route a software target cleanly from discovery to verified CLI, portable `SKILL.md`, and stdio `mcp.json` using strict JSON artifact gates.

## Prerequisites

- A concrete target identifier (local repo path, repo URL, installed binary path, IPC endpoint, OpenAPI URL, or running desktop process name).
- A writable workspace directory (`./workspace/<target-slug>/` by default).
- Stage gate definitions reviewed in [Stage Gates](./references/stage-gates.md).

## Procedure

1. Initialize `./workspace/<target-slug>/artifacts/00_pipeline_state.json`.
2. Invoke `01-probe-software-surface` -> `artifacts/01_surface_map.json`.
3. Invoke `02-design-command-contract` -> `artifacts/02_cli_contract.json`.
4. Invoke `03-scaffold-harness-package` -> `artifacts/03_scaffold_manifest.json`.
5. Invoke `04-implement-backend-adapter` -> `artifacts/04_backend_report.json`.
6. Invoke `05-build-stateful-repl-and-dryrun` -> `artifacts/05_state_report.json`.
7. Invoke `06-generate-contract-tests` -> `artifacts/06_test_plan.json`.
8. Invoke `07-audit-cli-security-and-portability` -> `artifacts/07_security_audit.json`.
9. Branch on `gate_status`: `"pass"` -> `08-export-agent-skill-and-mcp`; `"fail"` (`retry_count < 3`) -> `09-refine-failing-harness` -> re-run 06 & 07.

## Gotchas

- Never bypass `02_cli_contract.json`.
- Never allow silent Surface 5 fallback when Surfaces 1-4 are viable.
- Cap `09-refine-failing-harness` at 3 retries.

## Verification Checklist

- [ ] `artifacts/00_pipeline_state.json` records every completed stage.
- [ ] `08-export-agent-skill-and-mcp` ran only after `gate_status: "pass"`.

## Fail-Closed Rule

If any stage exits non-zero or omits its required JSON artifact, halt immediately and report the failing stage and stderr output.
