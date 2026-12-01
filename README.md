# cli-forge-skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Spec: agentskills.io](https://img.shields.io/badge/Spec-agentskills.io-green.svg)](https://agentskills.io)
[![CI: Validate Skills](https://github.com/mohanharsh33/cli-forge-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/mohanharsh33/cli-forge-skills/actions/workflows/validate.yml)
[![Python: 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg)](https://www.python.org/)

Turn **any** software—open-source repository, compiled binary, local IPC/WebSocket daemon, OpenAPI service, or closed desktop GUI—into a deterministic, sandboxed, agent-native CLI, portable `agentskills.io` skill, and thin stdio MCP server.

---

## Why `cli-forge-skills` Beats Monolithic CLI Generators

| Dimension | Monolithic Prompt Generators | `cli-forge-skills` |
| :--- | :--- | :--- |
| **Discovery Coverage** | Open-source repositories only | **5-Surface Priority Ladder:** Source -> Headless Binary -> Local IPC -> OpenAPI -> Semantic Accessibility Fallback |
| **Context Efficiency** | 600+ line monolithic SOP loaded every turn | 10 atomic skills with progressive disclosure and strict JSON artifact handoffs |
| **State Isolation** | Module-level globals (`_session`, `_json_mode`) | Strict Context-object isolation; zero module-level mutable state |
| **Security & Portability** | Reactive bug-fix patches per app | Mandatory AST gate blocking `shell=True`, raw `xml.etree`, path traversal, non-UTF-8 I/O, and raw `(x, y)` pixel clicking |
| **Blast-Radius Safety** | Direct execution on real files | Standardized `--dry-run`, undo/redo transaction journal, and window-modal guards |
| **Agent Distribution** | Fragmented vendor plugin folders | Single unified `skills/` + `agents/openai.yaml` tree plus optional stdio MCP manifest |

---

## 5-Surface Pipeline Architecture

```text
Target (Repo / Binary / IPC / OpenAPI / Desktop GUI)
        │
        ▼
[00-orchestrate-cli-forge] ──(Routes stages & halts fail-closed on exit != 0)
        │
        ├──▶ [01-probe-software-surface]
        │       ├─ scripts/probe_surface.py        (Surfaces 1-4)
        │       └─ scripts/probe_accessibility.py  (Surface 5 Fallback: UIA / AXUIElement / AT-SPI2)
        │                                          └──▶ artifacts/01_surface_map.json
        │
        ├──▶ [02-design-command-contract]  ──(scripts/validate_contract.py)──▶ artifacts/02_cli_contract.json
        │
        ├──▶ [03-scaffold-harness-package] ──(scripts/scaffold_cli.py)───────▶ artifacts/03_scaffold_manifest.json
        │
        ├──▶ [04-implement-backend-adapter] ──(Real Backend or Semantic UIA/AX/AT-SPI2 Bridge)
        │                                     └──▶ artifacts/04_backend_report.json
        │
        ├──▶ [05-build-stateful-repl-and-dryrun] ──(Context state + undo journal + modal guard)
        │                                          └──▶ artifacts/05_state_report.json
        │
        ├──▶ [06-generate-contract-tests]  ──(scripts/verify_json_purity.py)─▶ artifacts/06_test_plan.json
        │
        ├──▶ [07-audit-cli-security-and-portability] ──(scripts/audit_harness.py) ▶ artifacts/07_security_audit.json
        │       │
        │       └──(If FAIL)──▶ [09-refine-failing-harness] ──(Diff-scoped patch loop)──▶ Re-run 06 & 07
        │
        └──▶ [08-export-agent-skill-and-mcp] ──(scripts/export_skill.py)─────▶ artifacts/08_export_manifest.json
                                                                               (SKILL.md + openai.yaml + mcp.json)
```

---

## Quickstart & Cross-Agent Installation

Clone and verify the repository locally on Windows 11, macOS, or Linux:

```bash
git clone https://github.com/mohanharsh33/cli-forge-skills.git
cd cli-forge-skills
python scripts/validate_skills.py
python -m compileall -q skills scripts
```

Copy or import any skill folder (or the entire `skills/` directory) into your preferred `agentskills.io` client:

| AI Agent / Client | Project-Level Skill Path | User-Global Skill Path | How to Invoke |
| :--- | :--- | :--- | :--- |
| **Gemini Skills** | Upload `.zip` or `SKILL.md` via Customize -> Skills | Active across all chats | Type `/` or `@skill-name` (or auto-trigger) |
| **Claude Code** | `.claude/skills/<skill-name>/` | `~/.claude/skills/<skill-name>/` | Type `/skill-name` (or auto-trigger) |
| **Claude.ai** | Upload `.zip` via Customize -> Skills | Account library | Auto-trigger or mention skill |
| **OpenAI Codex** | `.agents/skills/<skill-name>/` | `~/.agents/skills/<skill-name>/` | Type `$skill-name` or `/skills` (or auto-trigger) |
| **Cursor** | `.cursor/skills/<skill-name>/` or `.agents/skills/` | `~/.cursor/skills/` | Auto-trigger or mention skill |
| **GitHub Copilot / VS Code** | `.github/skills/<skill-name>/` | User profile skills | Auto-trigger in agent mode |
| **Gemini CLI** | `.gemini/skills/<skill-name>/` | `~/.gemini/skills/<skill-name>/` | Auto-trigger or explicit invoke |

---

## Skill Catalog

See [`CATALOG.md`](./CATALOG.md) for full input/output schemas and trigger boundaries.

| Stage | Skill | Deterministic Script(s) | Purpose |
| :--- | :--- | :--- | :--- |
| **Core** | [`00-orchestrate-cli-forge`](./skills/00-orchestrate-cli-forge/SKILL.md) | — | Routes targets across all 9 stages with fail-closed artifact gates |
| **01** | [`01-probe-software-surface`](./skills/01-probe-software-surface/SKILL.md) | `probe_surface.py`, `probe_accessibility.py` | Probes Surfaces 1–4 first, falling back to semantic OS Accessibility trees only when required |
| **02** | [`02-design-command-contract`](./skills/02-design-command-contract/SKILL.md) | `validate_contract.py` | Locks noun-verb CLI grammar, Context state, `--json` envelope, and semantic UI selectors |
| **03** | [`03-scaffold-harness-package`](./skills/03-scaffold-harness-package/SKILL.md) | `scaffold_cli.py` | Generates PEP 420 UTF-8/Windows-11 safe CLI skeleton with zero module globals |
| **04** | [`04-implement-backend-adapter`](./skills/04-implement-backend-adapter/SKILL.md) | — | Implements real backend bridges or semantic UIA/`AXUIElement`/AT-SPI2 adapters |
| **05** | [`05-build-stateful-repl-and-dryrun`](./skills/05-build-stateful-repl-and-dryrun/SKILL.md) | — | Adds Context-scoped REPL, undo/redo journal, `--dry-run`, and modal focus guards |
| **06** | [`06-generate-contract-tests`](./skills/06-generate-contract-tests/SKILL.md) | `verify_json_purity.py` | Fuzz-tests `--json` stdout purity, exit codes, real outputs, and timeouts |
| **07** | [`07-audit-cli-security-and-portability`](./skills/07-audit-cli-security-and-portability/SKILL.md) | `audit_harness.py` | AST-blocks `shell=True`, raw XML, path traversal, globals, and `(x, y)` pixel clicks |
| **08** | [`08-export-agent-skill-and-mcp`](./skills/08-export-agent-skill-and-mcp/SKILL.md) | `export_skill.py` | Exports portable `SKILL.md` + `agents/openai.yaml` + thin stdio `mcp.json` |
| **09** | [`09-refine-failing-harness`](./skills/09-refine-failing-harness/SKILL.md) | — | Applies diff-scoped surgical fixes from failing audit/test artifacts (max 3 retries) |

---

## BYOK Configuration

All scripts are zero-dependency Python 3.12+ and require **no API keys** for local execution. Copy `.env.example` to `.env` only when probing authenticated OpenAPI/HTTP targets or customizing runtime defaults.

## Contributing

Read [`AGENTS.md`](./AGENTS.md) before opening a pull request. Every commit must pass `python scripts/validate_skills.py` and `python -m compileall -q skills scripts`.

## License

Released under the [MIT License](./LICENSE).

---

Maintained by **[Harsh Mohan (@mohanharsh33)](https://github.com/mohanharsh33)**
