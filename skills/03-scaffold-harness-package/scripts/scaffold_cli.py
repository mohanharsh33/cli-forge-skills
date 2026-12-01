#!/usr/bin/env python3
"""Deterministic PEP 420 CLI harness scaffolder from artifacts/02_cli_contract.json."""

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

    parser = argparse.ArgumentParser(description="Scaffold a PEP 420 CLI package from 02_cli_contract.json.")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/03_scaffold_manifest.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if not args.contract.exists():
        print(f"ERROR: contract not found: {args.contract}", file=sys.stderr)
        return 2
    if args.output_dir.exists() and any(args.output_dir.iterdir()) and not args.force:
        print("ERROR: output directory is not empty (pass --force).", file=sys.stderr)
        return 2

    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    pkg = contract["package_name"]
    cli_name = contract["cli_name"]
    src_pkg = args.output_dir / "src" / pkg
    timeout_default = int(contract["global_flags"]["timeout_ms_default"])
    cmds_json = json.dumps(contract["commands"], indent=2)

    pyproject = (
        '[build-system]\n'
        'requires = ["setuptools>=69.0"]\n'
        'build-backend = "setuptools.build_meta"\n\n'
        '[project]\n'
        f'name = "{cli_name}"\n'
        f'version = "{contract["version"]}"\n'
        'requires-python = ">=3.12"\n'
        'dependencies = []\n\n'
        '[project.scripts]\n'
        f'{cli_name} = "{pkg}.cli:main"\n\n'
        '[tool.setuptools.packages.find]\n'
        'where = ["src"]\n'
    )

    context_py = (
        'from __future__ import annotations\n'
        'from dataclasses import dataclass, field\n'
        'from pathlib import Path\n'
        'from typing import Any\n\n'
        'class HarnessError(Exception): exit_code = 3\n'
        'class UsageFailure(HarnessError): exit_code = 2\n'
        'class BackendFailure(HarnessError): exit_code = 3\n'
        'class PermissionFailure(HarnessError): exit_code = 4\n'
        'class TimeoutFailure(HarnessError): exit_code = 5\n'
        'class SecurityViolation(HarnessError): exit_code = 6\n\n'
        '@dataclass\n'
        'class HarnessContext:\n'
        '    cli_name: str\n'
        '    json_mode: bool = False\n'
        '    dry_run: bool = False\n'
        f'    timeout_ms: int = {timeout_default}\n'
        '    workspace_root: Path = field(default_factory=lambda: Path.cwd().resolve())\n'
        '    state_file: Path | None = None\n'
        '    warnings: list[str] = field(default_factory=list)\n'
        '    session_data: dict[str, Any] = field(default_factory=dict)\n\n'
        '    def resolve_safe_path(self, raw_path: str) -> Path:\n'
        '        candidate = (self.workspace_root / raw_path).resolve()\n'
        '        if not candidate.is_relative_to(self.workspace_root):\n'
        '            raise SecurityViolation(f"Path \'{raw_path}\' escapes workspace root.")\n'
        '        return candidate\n'
    )

    journal_py = (
        'from __future__ import annotations\n'
        'import datetime as dt, json, shutil\n'
        'from pathlib import Path\n'
        'from typing import Any\n\n'
        'def load_state(state_file: Path | None) -> dict[str, Any]:\n'
        '    if state_file is None or not state_file.exists():\n'
        '        return {"version": "1.1.0", "history": [], "redo_stack": [], "variables": {}}\n'
        '    return json.loads(state_file.read_text(encoding="utf-8"))\n\n'
        'def save_state(state_file: Path | None, state: dict[str, Any]) -> None:\n'
        '    if state_file is None:\n'
        '        return\n'
        '    state_file.parent.mkdir(parents=True, exist_ok=True)\n'
        '    tmp = state_file.with_suffix(state_file.suffix + ".tmp")\n'
        '    tmp.write_text(json.dumps(state, indent=2) + "\\n", encoding="utf-8")\n'
        '    tmp.replace(state_file)\n'
    )

    adapters_py = (
        'from __future__ import annotations\n'
        'from typing import Any\n'
        f'from {pkg}.context import BackendFailure, HarnessContext\n\n'
        'def execute_operation(ctx: HarnessContext, command_spec: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:\n'
        '    binding = command_spec["backend_binding"]\n'
        '    if ctx.dry_run:\n'
        '        return {"mode": command_spec["dry_run_behavior"], "surface": binding["surface"], "operation": binding["operation"], "params": params, "executed": False}\n'
        '    raise BackendFailure(f"Adapter not wired yet for {binding[\'operation\']}.")\n'
    )

    cli_py = (
        'from __future__ import annotations\n'
        'import argparse, json, sys\n'
        'from pathlib import Path\n'
        'from typing import Any\n'
        f'from {pkg}.adapters import execute_operation\n'
        f'from {pkg}.context import HarnessContext, HarnessError\n'
        f'from {pkg}.journal import load_state, save_state\n\n'
        f'CONTRACT_COMMANDS: list[dict[str, Any]] = json.loads({cmds_json!r})\n\n'
        'def build_parser() -> argparse.ArgumentParser:\n'
        f'    parser = argparse.ArgumentParser(prog="{cli_name}")\n'
        '    parser.add_argument("--json", dest="json_mode", action="store_true")\n'
        '    parser.add_argument("--dry-run", dest="dry_run", action="store_true")\n'
        '    parser.add_argument("--state-file", type=Path, default=None)\n'
        f'    parser.add_argument("--timeout-ms", type=int, default={timeout_default})\n'
        '    groups = parser.add_subparsers(dest="group", required=True)\n'
        '    grouped: dict[str, list[dict[str, Any]]] = {}\n'
        '    for spec in CONTRACT_COMMANDS:\n'
        '        grouped.setdefault(spec["group"], []).append(spec)\n'
        '    for gname, specs in grouped.items():\n'
        '        gp = groups.add_parser(gname)\n'
        '        actions = gp.add_subparsers(dest="action", required=True)\n'
        '        for spec in specs:\n'
        '            ap = actions.add_parser(spec["action"], help=spec["summary"])\n'
        '            for opt in spec.get("options", []):\n'
        '                kw: dict[str, Any] = {"dest": opt["name"], "required": bool(opt.get("required", False))}\n'
        '                if opt["type"] == "boolean":\n'
        '                    kw["action"] = "store_true"\n'
        '                    kw.pop("required", None)\n'
        '                ap.add_argument(opt["flag"], **kw)\n'
        '    return parser\n\n'
        'def main(argv: list[str] | None = None) -> int:\n'
        '    if hasattr(sys.stdout, "reconfigure"):\n'
        '        sys.stdout.reconfigure(encoding="utf-8")\n'
        '    if hasattr(sys.stderr, "reconfigure"):\n'
        '        sys.stderr.reconfigure(encoding="utf-8")\n'
        '    args = build_parser().parse_args(argv)\n'
        '    cmd_id = f"{args.group} {args.action}"\n'
        f'    ctx = HarnessContext(cli_name="{cli_name}", json_mode=bool(args.json_mode), dry_run=bool(args.dry_run), timeout_ms=int(args.timeout_ms), state_file=args.state_file)\n'
        '    ctx.session_data = load_state(ctx.state_file)\n'
        '    spec = next((c for c in CONTRACT_COMMANDS if c["group"] == args.group and c["action"] == args.action), None)\n'
        '    if spec is None:\n'
        '        return 2\n'
        '    reserved = {"group", "action", "json_mode", "dry_run", "state_file", "timeout_ms"}\n'
        '    params = {k: v for k, v in vars(args).items() if k not in reserved}\n'
        '    try:\n'
        '        data = execute_operation(ctx, spec, params)\n'
        '        env = {"ok": True, "command": cmd_id, "dry_run": ctx.dry_run, "data": data, "warnings": ctx.warnings, "error": None}\n'
        '        sys.stdout.write(json.dumps(env, ensure_ascii=False) + "\\n")\n'
        '        return 0\n'
        '    except HarnessError as exc:\n'
        '        env = {"ok": False, "command": cmd_id, "dry_run": ctx.dry_run, "data": None, "warnings": ctx.warnings, "error": {"code": exc.__class__.__name__, "message": str(exc)}}\n'
        '        if ctx.json_mode:\n'
        '            sys.stdout.write(json.dumps(env, ensure_ascii=False) + "\\n")\n'
        '        else:\n'
        '            sys.stderr.write(str(exc) + "\\n")\n'
        '        return exc.exit_code\n\n'
        'if __name__ == "__main__":\n'
        '    raise SystemExit(main())\n'
    )

    files = [
        write_utf8(args.output_dir / "pyproject.toml", pyproject),
        write_utf8(src_pkg / "__init__.py", f'__version__ = "{contract["version"]}"\n'),
        write_utf8(src_pkg / "context.py", context_py),
        write_utf8(src_pkg / "journal.py", journal_py),
        write_utf8(src_pkg / "adapters.py", adapters_py),
        write_utf8(src_pkg / "cli.py", cli_py),
    ]
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(
        json.dumps({"schema_version": "1.1.0", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "cli_name": cli_name, "package_name": pkg, "files": files}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"ok": True, "files_generated": len(files)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
