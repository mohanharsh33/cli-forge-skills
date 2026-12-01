---
name: 08-export-agent-skill-and-mcp
description: Compiles a security-audited CLI harness into a portable agentskills.io skill directory (SKILL.md with crisp <350-char description + agents/openai.yaml) and a thin stdio MCP server manifest (mcp.json), emitting artifacts/08_export_manifest.json. Use as Stage 8 of CLI Forge. Do NOT export unless 07_security_audit.json has gate_status == "pass".
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "08-export"
---

# Export Agent Skill and MCP

Package the verified CLI harness for dual consumption: portable `agentskills.io` clients and MCP-native agent runtimes.

## Prerequisites

- `artifacts/02_cli_contract.json` exists.
- `artifacts/07_security_audit.json` exists with `"gate_status": "pass"`.

## Procedure

1. Run the deterministic exporter:

```bash
python scripts/export_skill.py --contract artifacts/02_cli_contract.json --audit artifacts/07_security_audit.json --out-dir ./workspace/exports --manifest artifacts/08_export_manifest.json
```

2. Verify the exported bundle contains:
   - `exports/<cli-name>/SKILL.md`: uses only the 6 official `agentskills.io` frontmatter keys with a crisp 150-350 char `description` and exact `--json` / `--dry-run` invocation examples.
   - `exports/<cli-name>/agents/openai.yaml`: Codex UI display metadata.
   - `exports/<cli-name>/mcp.json`: thin stdio MCP server registration mapping each contract command to `<cli-name> --json <group> <action>`.
3. Confirm `artifacts/08_export_manifest.json` records all exported paths and hashes.

## Input and Output Contract

- **Input:** `02_cli_contract.json` + passing `07_security_audit.json`.
- **Output:** Portable skill directory, `mcp.json`, and `artifacts/08_export_manifest.json`.

## Worked Example (Good vs. Bad Export)

**Bad (Bloated / Unaudited):** Exports before Stage 07 passes, writes a 900-char frontmatter description that overflows Codex startup budgets, or embeds hardcoded local paths in `mcp.json`.

**Good (Portable & Gated):** Verifies `audit["gate_status"] == "pass"`, emits a ~220-char description with negative scope boundary, and registers `<cli-name>` cleanly via PATH/relative command in `mcp.json`.

## Gotchas

- **Bypassing the audit gate:** `scripts/export_skill.py` refuses to export if `07_security_audit.json` is missing or has `gate_status != "pass"`.
- **Codex metadata budget:** Keep exported `description` concise (150-350 chars) so users can load dozens of forged CLI skills simultaneously without exhausting context.

## Verification Checklist

- [ ] `scripts/export_skill.py` exited `0` after confirming `gate_status == "pass"`.
- [ ] Exported `SKILL.md` passes `scripts/validate_skills.py`.
- [ ] `mcp.json` parses as valid UTF-8 JSON with zero hardcoded secrets or absolute user paths.

## Fail-Closed Rule

If `07_security_audit.json` is missing or reports `gate_status != "pass"`, exit immediately with code `6` (`security_violation`) and emit no export artifacts.
