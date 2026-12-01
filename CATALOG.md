# Skill Catalog — `cli-forge-skills`

Complete index of the 10 atomic skills, 7 deterministic Python 3.12+ scripts, and 3 Draft 2020-12 JSON Schemas in `cli-forge-skills`.

## Artifact Flow Overview

| Artifact File | Producer Skill | Consumer Skill(s) | Canonical Schema |
| :--- | :--- | :--- | :--- |
| `artifacts/00_pipeline_state.json` | `00-orchestrate-cli-forge` | All stages | Internal stage tracker |
| `artifacts/01_surface_map.json` | `01-probe-software-surface` | `02-design-command-contract` | [`schemas/surface-map.schema.json`](./schemas/surface-map.schema.json) |
| `artifacts/02_cli_contract.json` | `02-design-command-contract` | `03`, `04`, `06`, `08` | [`schemas/cli-contract.schema.json`](./schemas/cli-contract.schema.json) |
| `artifacts/03_scaffold_manifest.json` | `03-scaffold-harness-package` | `04`, `05` | Manifest JSON |
| `artifacts/04_backend_report.json` | `04-implement-backend-adapter` | `05`, `06` | Adapter report JSON |
| `artifacts/05_state_report.json` | `05-build-stateful-repl-and-dryrun` | `06`, `07` | State report JSON |
| `artifacts/06_test_plan.json` | `06-generate-contract-tests` | `07`, `09` | Test report JSON |
| `artifacts/07_security_audit.json` | `07-audit-cli-security-and-portability` | `08`, `09` | [`schemas/audit-report.schema.json`](./schemas/audit-report.schema.json) |
| `artifacts/08_export_manifest.json` | `08-export-agent-skill-and-mcp` | End-user / Agent client | Export manifest JSON |
| `artifacts/09_patch_report.json` | `09-refine-failing-harness` | `06`, `07` | Patch report JSON |

## Skills Index

| # | Skill Name | Stage | Script(s) | Negative Scope Boundary |
| :---: | :--- | :--- | :--- | :--- |
| 0 | [`00-orchestrate-cli-forge`](./skills/00-orchestrate-cli-forge/SKILL.md) | Core | — | Do NOT write backend code or AST audits directly; delegate to Stages 01–09. |
| 1 | [`01-probe-software-surface`](./skills/01-probe-software-surface/SKILL.md) | Discovery | `probe_surface.py`, `probe_accessibility.py` | Do NOT design CLI flags or scaffold files; output `01_surface_map.json` only. |
| 2 | [`02-design-command-contract`](./skills/02-design-command-contract/SKILL.md) | Architecture | `validate_contract.py` | Do NOT generate Python source code; lock `02_cli_contract.json` only. |
| 3 | [`03-scaffold-harness-package`](./skills/03-scaffold-harness-package/SKILL.md) | Scaffolding | `scaffold_cli.py` | Do NOT implement live backend calls or fake stubs; build the typed skeleton only. |
| 4 | [`04-implement-backend-adapter`](./skills/04-implement-backend-adapter/SKILL.md) | Integration | — | Do NOT reimplement target app logic in Python; bridge the real backend or semantic Accessibility tree. |
| 5 | [`05-build-stateful-repl-and-dryrun`](./skills/05-build-stateful-repl-and-dryrun/SKILL.md) | State & Safety | — | Do NOT introduce module-level globals; keep all session/journal state inside the Context object. |
| 6 | [`06-generate-contract-tests`](./skills/06-generate-contract-tests/SKILL.md) | Verification | `verify_json_purity.py` | Do NOT mock away real backend outputs in E2E contract tests; verify stdout purity and exit codes. |
| 7 | [`07-audit-cli-security-and-portability`](./skills/07-audit-cli-security-and-portability/SKILL.md) | Security Gate | `audit_harness.py` | Do NOT edit failing code directly; emit `07_security_audit.json` and hand off to Stage 09. |
| 8 | [`08-export-agent-skill-and-mcp`](./skills/08-export-agent-skill-and-mcp/SKILL.md) | Distribution | `export_skill.py` | Do NOT export unless `07_security_audit.json` has `gate_status == "pass"`. |
| 9 | [`09-refine-failing-harness`](./skills/09-refine-failing-harness/SKILL.md) | Recovery | — | Do NOT rewrite passing modules; apply diff-scoped patches bounded to `refine_handoff.target_files`. |
