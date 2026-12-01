#!/usr/bin/env python3
"""Deterministic JSON stdout purity and exit-code verifier for forged CLIs."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

REQUIRED_ENVELOPE_KEYS = {"ok", "command", "dry_run", "data", "warnings", "error"}


def synthesize_option_args(options: list[dict[str, Any]], workspace: Path) -> list[str]:
    argv: list[str] = []
    for opt in options:
        if not opt.get("required", False):
            continue
        flag, otype = opt["flag"], opt["type"]
        if otype == "boolean":
            argv.append(flag)
        elif otype == "integer":
            argv.extend([flag, "1"])
        elif otype == "number":
            argv.extend([flag, "1.0"])
        elif otype == "path":
            dummy = workspace / "dry_run_probe.txt"
            dummy.write_text("probe\n", encoding="utf-8")
            argv.extend([flag, dummy.name])
        elif otype == "json":
            argv.extend([flag, "{}"])
        else:
            argv.extend([flag, "sample"])
    return argv


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Verify strict --json stdout purity across all contract commands.")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--src-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/06_test_plan.json"))
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()

    if not args.contract.exists() or not args.src_dir.is_dir():
        print("ERROR: --contract or --src-dir not found.", file=sys.stderr)
        return 2

    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    pkg = contract["package_name"]
    workspace = args.src_dir.resolve().parent
    env = os.environ.copy()
    env["PYTHONPATH"] = str(args.src_dir.resolve()) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    results: list[dict[str, Any]] = []
    failed = 0
    for spec in contract["commands"]:
        cmd_id = f"{spec['group']} {spec['action']}"
        cli_args = ["--json", "--dry-run", spec["group"], spec["action"], *synthesize_option_args(spec.get("options", []), workspace)]
        proc = subprocess.run([sys.executable, "-m", f"{pkg}.cli", *cli_args], cwd=str(workspace), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.timeout, shell=False, check=False)
        issues: list[str] = []
        if proc.returncode != 0:
            issues.append(f"Expected exit 0, got {proc.returncode}.")
        try:
            parsed = json.loads(proc.stdout)
            if not isinstance(parsed, dict) or not REQUIRED_ENVELOPE_KEYS.issubset(parsed.keys()):
                issues.append("Envelope missing required keys.")
        except json.JSONDecodeError as exc:
            issues.append(f"Non-JSON stdout leak: {exc}")
        if issues:
            failed += 1
        results.append({"command": cmd_id, "status": "pass" if not issues else "fail", "exit_code": proc.returncode, "issues": issues})

    report = {"schema_version": "1.1.0", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "cli_name": contract["cli_name"], "gate_status": "pass" if failed == 0 else "fail", "total_commands": len(results), "failed_commands": failed, "results": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": failed == 0, "failed_commands": failed, "output": str(args.output)}))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
