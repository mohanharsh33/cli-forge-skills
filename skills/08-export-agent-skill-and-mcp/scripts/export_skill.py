#!/usr/bin/env python3
"""Export a security-audited CLI harness as an agentskills.io skill + thin stdio mcp.json."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def write_utf8(path: Path, content: str) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return {"path": str(path.as_posix()), "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Export verified CLI harness as portable SKILL.md + openai.yaml + mcp.json.")
    parser.add_argument("--contract", type=Path, required=True, help="Path to 02_cli_contract.json.")
    parser.add_argument("--audit", type=Path, required=True, help="Path to 07_security_audit.json.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory to write exported skill bundle.")
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/08_export_manifest.json"), help="Output export manifest JSON.")
    args = parser.parse_args()

    if not args.contract.exists() or not args.audit.exists():
        print("ERROR: --contract or --audit file missing.", file=sys.stderr)
        return 2

    audit = json.loads(args.audit.read_text(encoding="utf-8"))
    if audit.get("gate_status") != "pass":
        print("SECURITY VIOLATION: refusing export because 07_security_audit.json gate_status != 'pass'.", file=sys.stderr)
        return 6

    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    cli_name = contract["cli_name"]
    version = contract["version"]
    surface = contract["source_surface"]
    commands = contract["commands"]

    groups = sorted({c["group"] for c in commands})
    desc = (
        f"Drives {cli_name} ({surface} surface) via deterministic --json and --dry-run CLI commands "
        f"across {', '.join(groups[:5])}. Use when automating {cli_name} workflows. "
        f"Do NOT use raw shell strings or pixel clicks; invoke the installed {cli_name} binary."
    )[:340]

    cmd_rows = "\n".join(
        f"| `{cli_name} --json {c['group']} {c['action']}` | {c['summary']} | `{c['dry_run_behavior']}` |"
        for c in commands
    )
    skill_md = f"""---
name: {cli_name}
description: {desc}
license: MIT
compatibility: Requires {cli_name} CLI installed on PATH (Python 3.12+). Works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "{version}"
  generated-by: "cli-forge-skills"
  surface: "{surface}"
---

# {cli_name}

Deterministic, sandboxed CLI harness forged by `cli-forge-skills` (`{surface}` surface).

## Commands

| Command | Summary | Dry-Run Mode |
| :--- | :--- | :--- |
{cmd_rows}

## Safe Usage Rules

1. Run `--dry-run --json` first on any mutating or destructive command.
2. Parse only `stdout` as JSON; inspect `stderr` for diagnostics.
3. Respect exit codes: `0` ok, `2` usage, `3` backend, `4` permission, `5` timeout, `6` security violation.
"""

    openai_yaml = f"""interface:
  display_name: "{cli_name}"
  short_description: "Agent-native {surface} CLI harness for {cli_name} with --json and --dry-run support."
policy:
  allow_implicit_invocation: true
"""

    mcp_manifest = {
        "schema_version": "1.1.0",
        "mcpServers": {
            cli_name: {
                "command": cli_name,
                "args": ["--json"],
                "transport": "stdio",
                "tools": [
                    {
                        "name": f"{c['group']}_{c['action']}".replace("-", "_"),
                        "description": c["summary"],
                        "argv_prefix": ["--json", c["group"], c["action"]],
                        "supports_dry_run": True,
                    }
                    for c in commands
                ],
            }
        },
    }

    target_dir = args.out_dir / cli_name
    exported = [
        write_utf8(target_dir / "SKILL.md", skill_md),
        write_utf8(target_dir / "agents" / "openai.yaml", openai_yaml),
        write_utf8(target_dir / "mcp.json", json.dumps(mcp_manifest, indent=2) + "\n"),
    ]

    manifest = {
        "schema_version": "1.1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "cli_name": cli_name,
        "audit_gate_status": "pass",
        "exported_files": exported,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "cli_name": cli_name, "files_exported": len(exported), "manifest": str(args.manifest)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
