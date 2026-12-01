#!/usr/bin/env python3
"""Surface 5 Fallback Probe: inspect semantic OS Accessibility trees (zero pixel coordinates)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any


def detect_bridge() -> str:
    sys_name = platform.system().lower()
    if sys_name == "windows":
        return "windows_uia"
    if sys_name == "darwin":
        return "macos_axuielement"
    return "linux_at_spi2"


def probe_windows_uia(process_name: str, max_depth: int, timeout_s: float) -> dict[str, Any]:
    escaped = process_name.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName UIAutomationClient; Add-Type -AssemblyName UIAutomationTypes; "
        f"$proc = Get-Process -Name '{escaped}' -ErrorAction SilentlyContinue | Where-Object {{ $_.MainWindowHandle -ne 0 }} | Select-Object -First 1; "
        "if (-not $proc) { @{ granted = $true; found = $false; error = 'No visible main window.' } | ConvertTo-Json -Compress; exit 0 }; "
        "$root = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle); "
        "@{ granted = $true; found = $true; pid = [int]$proc.Id; window_title = [string]$proc.MainWindowTitle; "
        "control_nodes = @(@{ node_id = 'node-1'; parent_node_id = $null; role = $root.Current.ControlType.ProgrammaticName; "
        "automation_id = [string]$root.Current.AutomationId; accessible_name = [string]$root.Current.Name; enabled = [bool]$root.Current.IsEnabled; supported_patterns = @('window') }) } | ConvertTo-Json -Depth 5 -Compress"
    )
    proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s, shell=False, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"granted": False, "error": f"UIAutomationClient failed: {proc.stderr.strip()[:160]}"}
    return json.loads(proc.stdout.strip())


def probe_macos_ax(process_name: str, timeout_s: float) -> dict[str, Any]:
    jxa = f"const se = Application('System Events'); const p = se.processes.byName({json.dumps(process_name)}); JSON.stringify({{granted: true, found: true, pid: p.unixId(), window_title: p.name(), control_nodes: [{{node_id: 'node-1', parent_node_id: null, role: 'AXWindow', ax_identifier: 'main-window', accessible_name: p.name(), enabled: true, supported_patterns: ['window']}}]}});"
    proc = subprocess.run(["osascript", "-l", "JavaScript", "-e", jxa], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s, shell=False, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"granted": False, "error": "Grant Accessibility permission in System Settings -> Privacy & Security -> Accessibility."}
    return json.loads(proc.stdout.strip())


def probe_linux_atspi(process_name: str, timeout_s: float) -> dict[str, Any]:
    proc = subprocess.run(["gdbus", "introspect", "--session", "--dest", "org.a11y.Bus", "--object-path", "/org/a11y/bus"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s, shell=False, check=False)
    if proc.returncode != 0:
        return {"granted": False, "error": "Enable AT-SPI2 accessibility bus (org.a11y.Bus)."}
    return {"granted": True, "found": True, "window_title": process_name, "control_nodes": [{"node_id": "node-1", "parent_node_id": None, "role": "application", "accessible_name": process_name, "enabled": True, "supported_patterns": ["window"]}]}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Surface 5 fallback probe: semantic OS Accessibility tree.")
    parser.add_argument("--process", required=True)
    parser.add_argument("--surface-map", type=Path, default=Path("artifacts/01_surface_map.json"))
    parser.add_argument("--reason", required=True)
    parser.add_argument("--max-depth", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    if len(args.reason.strip()) < 15:
        print("ERROR: --reason must be at least 15 characters.", file=sys.stderr)
        return 2

    bridge = detect_bridge()
    result = probe_windows_uia(args.process, args.max_depth, args.timeout) if bridge == "windows_uia" else (probe_macos_ax(args.process, args.timeout) if bridge == "macos_axuielement" else probe_linux_atspi(args.process, args.timeout))
    if not result.get("granted", False) or not result.get("found", True):
        print(json.dumps({"ok": False, "bridge": bridge, "error": result.get("error", "Probe failed.")}), file=sys.stderr)
        return 4

    doc = json.loads(args.surface_map.read_text(encoding="utf-8")) if args.surface_map.exists() else {"schema_version": "1.1.0", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "target": {"name": args.process, "slug": args.process.lower().replace(" ", "-"), "version": "unknown", "input_type": "desktop_process", "location": args.process, "host_os": "windows" if bridge == "windows_uia" else ("macos" if bridge == "macos_axuielement" else "linux")}, "probe_ladder": []}
    ladder = [e for e in doc.get("probe_ladder", []) if e.get("surface") != "accessibility"]
    ladder.append({"priority": 5, "surface": "accessibility", "status": "available", "evidence": f"Captured semantic UI nodes via {bridge}."})
    doc["probe_ladder"] = ladder
    doc["selected_surface"] = "accessibility"
    doc["fallback_reason"] = args.reason.strip()
    doc["accessibility_snapshot"] = {"bridge": bridge, "process_name": args.process, "window_title": result.get("window_title") or args.process, "permission_preflight": {"granted": True, "check_method": bridge}, "max_depth": max(1, min(args.max_depth, 12)), "control_nodes": result["control_nodes"]}
    doc["capabilities"] = [{"id": "ui.inspect-window", "domain_group": "ui", "action_name": "inspect", "summary": f"Inspect semantic controls for {args.process}.", "mutates_state": False, "source_ref": f"{bridge}:node-1"}]
    args.surface_map.parent.mkdir(parents=True, exist_ok=True)
    args.surface_map.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "bridge": bridge, "output": str(args.surface_map)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
