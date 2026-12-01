# AGENTS.md

Operating contract for human contributors and AI coding agents (Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, Gemini CLI) working in `cli-forge-skills`.

## Core Architectural Rules

- Follow the open `agentskills.io` specification for every skill under `skills/<skill-name>/`.
- Use ONLY the 6 portable YAML frontmatter keys: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`.
- Ship `agents/openai.yaml` inside every skill for Codex UI metadata and implicit-invocation policy.
- Keep every `SKILL.md` strictly under 500 lines; place deep rubrics in `references/`, schemas in `assets/` (and canonical copies in `schemas/`), and deterministic logic in `scripts/`.
- Write cross-platform Python 3.12+ stdlib-first code (`pathlib.Path`, explicit `encoding="utf-8"`, `argparse` with `--help`, clean exit codes) that runs identically on Windows 11, macOS, and Linux.
- Never commit API keys, secrets, absolute user paths, or third-party copyleft snippets.

## Pipeline & Surface 5 Invariants

- Preserve the 5-Surface Priority Ladder: `source_repo` -> `headless_binary` -> `local_ipc` -> `http_openapi` -> `accessibility`.
- Never emit or accept raw `(x, y)` pixel coordinates or OCR clicking in any schema, template, or generated harness.
- Every Surface 5 Accessibility command must enforce `dry_run_behavior: "resolve_only"`, explicit `timeout_ms`, OS permission preflight checks, and `modal_guard: true`.
- Every generated harness must use Context-object state isolation (`allow_module_globals: false`).

## Required Checks Before Every Commit

```bash
python scripts/validate_skills.py
python -m compileall -q skills scripts
```
