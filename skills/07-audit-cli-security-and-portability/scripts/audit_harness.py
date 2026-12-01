#!/usr/bin/env python3
"""Deterministic AST security, portability, and Surface 5 Accessibility auditor."""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

ALL_RULES = [
    "forbid_shell_true",
    "enforce_defusedxml",
    "enforce_realpath_sandbox",
    "forbid_module_globals",
    "enforce_utf8_io",
    "forbid_hardcoded_secrets",
    "windows_path_safety",
    "json_stdout_purity",
    "exit_code_compliance",
    "dry_run_support",
    "forbid_pixel_coordinates",
    "enforce_accessibility_timeout",
    "enforce_permission_preflight",
    "enforce_modal_guard",
]

SECRET_RES = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]
PIXEL_CALL_NAMES = {"pyautogui", "pynput", "xdotool", "mouse"}
PIXEL_METHODS = {"click", "moveTo", "move", "dragTo", "mousemove"}
RAW_XML_MODULES = {"xml.etree.ElementTree", "xml.dom.minidom", "xml.sax"}


def add_finding(
    findings: list[dict[str, Any]],
    rule_id: str,
    severity: str,
    category: str,
    file_path: str,
    line: int,
    message: str,
    remediation: str,
    symbol: str = "",
) -> None:
    fid = f"F-{len(findings) + 1:03d}"
    entry: dict[str, Any] = {
        "finding_id": fid,
        "rule_id": rule_id,
        "severity": severity,
        "category": category,
        "file_path": file_path,
        "line": max(1, int(line)),
        "message": message[:300],
        "remediation": remediation[:300],
        "auto_fixable": severity in {"high", "medium", "low"},
    }
    if symbol:
        entry["symbol_or_snippet"] = symbol[:240]
    findings.append(entry)


def audit_python_file(py_file: Path, rel_path: str, findings: list[dict[str, Any]]) -> dict[str, bool]:
    source = py_file.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=rel_path)
    except SyntaxError as exc:
        add_finding(
            findings,
            "exit_code_compliance",
            "critical",
            "contract",
            rel_path,
            exc.lineno or 1,
            f"Python SyntaxError prevents auditing: {exc.msg}",
            "Fix the Python syntax error and re-run compileall before auditing.",
        )
        return {
            "has_realpath_sandbox": False,
            "has_dry_run": False,
            "has_exit_codes": False,
            "has_timeout": False,
            "has_permission_preflight": False,
            "has_modal_guard": False,
        }

    signals = {
        "has_realpath_sandbox": "is_relative_to" in source or "resolve_safe_path" in source,
        "has_dry_run": "dry_run" in source,
        "has_exit_codes": "exit_code" in source,
        "has_timeout": "timeout" in source,
        "has_permission_preflight": "PermissionFailure" in source or "permission" in source.lower(),
        "has_modal_guard": "modal_guard" in source or "IsModal" in source or "modal" in source.lower(),
    }

    for lineno, line in enumerate(source.splitlines(), start=1):
        for pat in SECRET_RES:
            if pat.search(line):
                add_finding(
                    findings,
                    "forbid_hardcoded_secrets",
                    "critical",
                    "security",
                    rel_path,
                    lineno,
                    "Potential hardcoded API key or access token detected.",
                    "Read credentials exclusively from environment variables via os.getenv().",
                )
        if re.search(r"['\"][A-Za-z]:\\Users\\", line):
            add_finding(
                findings,
                "windows_path_safety",
                "high",
                "portability",
                rel_path,
                lineno,
                "Hardcoded user-specific Windows path detected.",
                "Use pathlib.Path and relative workspace paths instead of absolute user paths.",
            )

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and not target.id.isupper() and not target.id.startswith("__"):
                    if isinstance(node.value, (ast.Dict, ast.List, ast.Set)):
                        add_finding(
                            findings,
                            "forbid_module_globals",
                            "high",
                            "state_isolation",
                            rel_path,
                            node.lineno,
                            f"Mutable module-level global '{target.id}' violates Context isolation.",
                            "Move runtime state into HarnessContext fields.",
                            target.id,
                        )

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in RAW_XML_MODULES:
                    add_finding(
                        findings,
                        "enforce_defusedxml",
                        "critical",
                        "security",
                        rel_path,
                        node.lineno,
                        f"Unsafe XML parser import '{alias.name}' is vulnerable to XXE.",
                        "Replace with defusedxml.ElementTree or an XXE-safe parser.",
                        alias.name,
                    )
                if alias.name.split(".")[0] in PIXEL_CALL_NAMES:
                    add_finding(
                        findings,
                        "forbid_pixel_coordinates",
                        "critical",
                        "accessibility",
                        rel_path,
                        node.lineno,
                        f"Pixel-clicking library '{alias.name}' is forbidden.",
                        "Use semantic UIA, AXUIElement, or AT-SPI2 patterns instead of pixel coordinates.",
                        alias.name,
                    )
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module in RAW_XML_MODULES:
                add_finding(
                    findings,
                    "enforce_defusedxml",
                    "critical",
                    "security",
                    rel_path,
                    node.lineno,
                    f"Unsafe XML parser import from '{node.module}'.",
                    "Replace with defusedxml.",
                    node.module,
                )
            if node.module.split(".")[0] in PIXEL_CALL_NAMES:
                add_finding(
                    findings,
                    "forbid_pixel_coordinates",
                    "critical",
                    "accessibility",
                    rel_path,
                    node.lineno,
                    f"Pixel-clicking import from '{node.module}' is forbidden.",
                    "Replace with semantic OS Accessibility bridge calls.",
                    node.module,
                )
        elif isinstance(node, ast.Call):
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    add_finding(
                        findings,
                        "forbid_shell_true",
                        "critical",
                        "security",
                        rel_path,
                        node.lineno,
                        "subprocess call with shell=True enables command injection.",
                        "Pass an explicit list[str] argv with shell=False.",
                        "shell=True",
                    )
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                mode_is_bin = any(
                    isinstance(a, ast.Constant) and isinstance(a.value, str) and "b" in a.value
                    for a in node.args[1:2]
                )
                if not has_enc and not mode_is_bin:
                    add_finding(
                        findings,
                        "enforce_utf8_io",
                        "medium",
                        "portability",
                        rel_path,
                        node.lineno,
                        "Text open() call missing explicit encoding='utf-8'.",
                        "Add encoding='utf-8' to prevent Windows GBK/cp1252 crashes.",
                        "open()",
                    )
            if isinstance(node.func, ast.Attribute) and node.func.attr in PIXEL_METHODS:
                if isinstance(node.func.value, ast.Name) and node.func.value.id in PIXEL_CALL_NAMES:
                    add_finding(
                        findings,
                        "forbid_pixel_coordinates",
                        "critical",
                        "accessibility",
                        rel_path,
                        node.lineno,
                        f"Forbidden pixel-coordinate call '{node.func.value.id}.{node.func.attr}()'.",
                        "Use semantic Accessibility control pattern invocation.",
                        f"{node.func.value.id}.{node.func.attr}",
                    )
    return signals


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Run deterministic AST security and portability audit on a forged CLI.")
    parser.add_argument("--contract", type=Path, required=True, help="Path to 02_cli_contract.json.")
    parser.add_argument("--src-dir", type=Path, required=True, help="Path to generated harness src/ directory.")
    parser.add_argument("--test-plan", type=Path, default=None, help="Optional 06_test_plan.json from Stage 06.")
    parser.add_argument("--output", type=Path, default=Path("artifacts/07_security_audit.json"), help="Output audit report JSON.")
    args = parser.parse_args()

    if not args.contract.exists() or not args.src_dir.is_dir():
        print("ERROR: --contract file or --src-dir directory not found.", file=sys.stderr)
        return 2

    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    source_surface = contract["source_surface"]
    py_files = sorted(args.src_dir.rglob("*.py"))
    if not py_files:
        print(f"ERROR: no Python files found under {args.src_dir}", file=sys.stderr)
        return 2

    findings: list[dict[str, Any]] = []
    agg = {
        "has_realpath_sandbox": False,
        "has_dry_run": False,
        "has_exit_codes": False,
        "has_timeout": False,
        "has_permission_preflight": False,
        "has_modal_guard": False,
    }
    for pf in py_files:
        rel = str(pf.relative_to(args.src_dir).as_posix())
        sig = audit_python_file(pf, rel, findings)
        for k, v in sig.items():
            agg[k] = agg[k] or v

    if not agg["has_realpath_sandbox"]:
        add_finding(findings, "enforce_realpath_sandbox", "high", "security", "context.py", 1, "No workspace path-traversal sandbox check detected.", "Implement Path.resolve() + is_relative_to() in HarnessContext.")
    if not agg["has_dry_run"]:
        add_finding(findings, "dry_run_support", "high", "contract", "cli.py", 1, "No --dry-run handling detected in CLI package.", "Implement --dry-run preview/resolve_only support.")
    if not agg["has_exit_codes"]:
        add_finding(findings, "exit_code_compliance", "medium", "contract", "context.py", 1, "No typed exit_code error hierarchy detected.", "Map errors cleanly to exit codes 0/2/3/4/5/6.")

    if args.test_plan and args.test_plan.exists():
        tplan = json.loads(args.test_plan.read_text(encoding="utf-8"))
        if tplan.get("gate_status") != "pass":
            add_finding(findings, "json_stdout_purity", "high", "contract", "cli.py", 1, "Stage 06 verify_json_purity.py reported failures.", "Eliminate stray stdout output and ensure strict JSON envelope.")

    is_ax = source_surface == "accessibility"
    if is_ax:
        if not agg["has_timeout"]:
            add_finding(findings, "enforce_accessibility_timeout", "high", "accessibility", "adapters.py", 1, "Surface 5 harness missing explicit timeout_ms bound.", "Enforce bounded polling timeout on every Accessibility wait.")
        if not agg["has_permission_preflight"]:
            add_finding(findings, "enforce_permission_preflight", "high", "accessibility", "adapters.py", 1, "Surface 5 harness missing OS accessibility permission preflight.", "Add preflight check raising PermissionFailure (exit 4).")
        if not agg["has_modal_guard"]:
            add_finding(findings, "enforce_modal_guard", "high", "accessibility", "adapters.py", 1, "Surface 5 harness missing modal_guard check.", "Verify no unexpected modal dialog blocks controls before action.")

    check_results: dict[str, dict[str, Any]] = {}
    ax_only_rules = {"enforce_accessibility_timeout", "enforce_permission_preflight", "enforce_modal_guard"}
    for rule in ALL_RULES:
        count = sum(1 for f in findings if f["rule_id"] == rule)
        if rule in ax_only_rules and not is_ax and count == 0:
            status = "not_applicable"
        else:
            status = "fail" if count > 0 else "pass"
        check_results[rule] = {"status": status, "findings_count": count}

    failed_checks = sum(1 for v in check_results.values() if v["status"] == "fail")
    passed_checks = sum(1 for v in check_results.values() if v["status"] == "pass")
    sev_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("critical", "high", "medium", "low")}
    gate_status = "pass" if (failed_checks == 0 and sev_counts["critical"] == 0 and sev_counts["high"] == 0) else "fail"

    report: dict[str, Any] = {
        "schema_version": "1.1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target_cli": {
            "cli_name": contract["cli_name"],
            "package_root": str(args.src_dir.as_posix()),
            "source_surface": source_surface,
            "files_scanned": len(py_files),
        },
        "gate_status": gate_status,
        "summary": {
            "total_checks": len(ALL_RULES),
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "critical_count": sev_counts["critical"],
            "high_count": sev_counts["high"],
            "medium_count": sev_counts["medium"],
            "low_count": sev_counts["low"],
        },
        "check_results": check_results,
        "findings": findings,
    }
    if gate_status == "fail":
        report["refine_handoff"] = {
            "blocking_finding_ids": [f["finding_id"] for f in findings],
            "target_files": sorted({f["file_path"] for f in findings}),
            "max_retry_budget": 3,
        }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": gate_status == "pass", "gate_status": gate_status, "findings": len(findings), "output": str(args.output)}))
    return 0 if gate_status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
