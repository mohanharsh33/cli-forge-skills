#!/usr/bin/env python3
"""Zero-dependency validator for artifacts/02_cli_contract.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

VALID_SURFACES = {"source_repo", "headless_binary", "local_ipc", "http_openapi", "accessibility"}
REQUIRED_SECURITY = {"forbid_shell_true", "enforce_defusedxml", "enforce_utf8_io", "enforce_realpath_sandbox", "forbid_pixel_coordinates"}
REQUIRED_EXIT_CODES = {"success": 0, "usage_error": 2, "backend_error": 3, "permission_error": 4, "timeout_error": 5, "security_violation": 6}
FORBIDDEN_PIXEL_KEYS = {"x", "y", "left", "top", "right", "bottom", "bbox", "coordinates"}
KEBAB_RE = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
CLI_RE = re.compile(r"^[a-z][a-z0-9-]{2,48}$")
PKG_RE = re.compile(r"^[a-z][a-z0-9_]{2,48}$")


def validate_contract(doc: dict[str, Any], surface_map: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    if doc.get("schema_version") != "1.1.0":
        errors.append("schema_version must be '1.1.0'.")
    if not CLI_RE.match(str(doc.get("cli_name", ""))):
        errors.append("cli_name must be lowercase kebab-case.")
    if not PKG_RE.match(str(doc.get("package_name", ""))):
        errors.append("package_name must be lowercase snake_case.")
    if doc.get("source_surface") not in VALID_SURFACES:
        errors.append("Invalid source_surface.")
    if surface_map and doc.get("source_surface") != surface_map.get("selected_surface"):
        errors.append("source_surface mismatches 01_surface_map.json.")
    state = doc.get("state_model", {})
    if state.get("context_object_isolated") is not True or state.get("allow_module_globals") is not False:
        errors.append("Context isolation invariant violated.")
    sec = doc.get("security_invariants", {})
    for key in REQUIRED_SECURITY:
        if sec.get(key) is not True:
            errors.append(f"security_invariants.{key} must be true.")
    exits = doc.get("exit_codes", {})
    for key, val in REQUIRED_EXIT_CODES.items():
        if exits.get(key) != val:
            errors.append(f"exit_codes.{key} must equal {val}.")
    commands = doc.get("commands")
    if not isinstance(commands, list) or not commands:
        errors.append("commands must be a non-empty list.")
        return errors
    seen: set[tuple[str, str]] = set()
    has_destructive = False
    for idx, cmd in enumerate(commands):
        g, a = str(cmd.get("group", "")), str(cmd.get("action", ""))
        if not KEBAB_RE.match(g) or not KEBAB_RE.match(a):
            errors.append(f"commands[{idx}]: invalid group/action.")
        if (g, a) in seen:
            errors.append(f"commands[{idx}]: duplicate command '{g} {a}'.")
        seen.add((g, a))
        if cmd.get("destructive") is True:
            has_destructive = True
        binding = cmd.get("backend_binding", {})
        if binding.get("surface") == "accessibility":
            if cmd.get("dry_run_behavior") != "resolve_only":
                errors.append(f"commands[{idx}]: accessibility dry_run_behavior must be 'resolve_only'.")
            ax = binding.get("accessibility_binding", {})
            if ax.get("modal_guard") is not True or ax.get("permission_preflight_required") is not True:
                errors.append(f"commands[{idx}]: modal_guard and permission_preflight_required must be true.")
            for node in ax.get("selector_chain", []):
                if FORBIDDEN_PIXEL_KEYS.intersection(node.keys()):
                    errors.append(f"commands[{idx}]: forbidden pixel keys in selector_chain.")
    if has_destructive and state.get("rollback_on_destructive") is not True:
        errors.append("rollback_on_destructive must be true when destructive commands exist.")
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Validate artifacts/02_cli_contract.json.")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--surface-map", type=Path, default=None)
    args = parser.parse_args()

    if not args.contract.exists():
        print(f"ERROR: contract not found: {args.contract}", file=sys.stderr)
        return 2
    doc = json.loads(args.contract.read_text(encoding="utf-8"))
    smap = json.loads(args.surface_map.read_text(encoding="utf-8")) if args.surface_map and args.surface_map.exists() else None
    errors = validate_contract(doc, smap)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "cli_name": doc["cli_name"], "command_count": len(doc["commands"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
