# CLI Forge Skills v1.0.0

First production clean-room release of **`cli-forge-skills`** — a 10-skill, 7-script, `agentskills.io`-compliant pipeline for turning any software into a deterministic, sandboxed, agent-native CLI, portable skill, and stdio MCP server.

## Highlights

- **5-Surface Priority Ladder:** Probes `source_repo` -> `headless_binary` -> `local_ipc` -> `http_openapi` -> semantic OS Accessibility fallback (`windows_uia`, `macos_axuielement`, `linux_at_spi2`) with zero pixel coordinates.
- **Strict JSON Artifact Gates:** Ships 3 Draft 2020-12 JSON Schemas (`surface-map.schema.json`, `cli-contract.schema.json`, `audit-report.schema.json`).
- **Security & Portability by Default:** AST gate (`audit_harness.py`) blocks `shell=True`, raw `xml.etree`, path traversal, module-level mutable globals, hardcoded secrets, non-UTF-8 I/O, and pixel-clicking libraries.
- **Cross-Agent Portability:** Unified `skills/` + `agents/openai.yaml` layout works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.

## Included Skill Pack (`pack-core`)

1. `00-orchestrate-cli-forge`
2. `01-probe-software-surface` (`probe_surface.py`, `probe_accessibility.py`)
3. `02-design-command-contract` (`validate_contract.py`)
4. `03-scaffold-harness-package` (`scaffold_cli.py`)
5. `04-implement-backend-adapter`
6. `05-build-stateful-repl-and-dryrun`
7. `06-generate-contract-tests` (`verify_json_purity.py`)
8. `07-audit-cli-security-and-portability` (`audit_harness.py`)
9. `08-export-agent-skill-and-mcp` (`export_skill.py`)
10. `09-refine-failing-harness`

## Quickstart & Verification

```bash
git clone https://github.com/mohanharsh33/cli-forge-skills.git
cd cli-forge-skills
python scripts/validate_skills.py
python -m compileall -q skills scripts
```

## License

MIT License — Maintained by Harsh Mohan (@mohanharsh33).
