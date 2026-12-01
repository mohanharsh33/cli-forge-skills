#!/usr/bin/env python3
"""Probe Surfaces 1-4 (source, binary, IPC, OpenAPI) and emit 01_surface_map.json."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def detect_host_os() -> str:
    sys_name = platform.system().lower()
    if sys_name == "windows":
        return "windows"
    if sys_name == "darwin":
        return "macos"
    return "linux"


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:48] or "target-app"


def probe_source_repo(target: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    path = Path(target)
    if path.is_dir():
        markers = ["pyproject.toml", "package.json", "Cargo.toml", "go.mod", "CMakeLists.txt", "setup.py"]
        found = [m for m in markers if (path / m).exists()]
        if found or (path / ".git").exists():
            return (
                {"priority": 1, "surface": "source_repo", "status": "available", "evidence": f"Local repo detected: {found or ['.git']}."},
                [{"id": "repo.inspect", "domain_group": "project", "action_name": "inspect", "summary": "Inspect local project metadata.", "mutates_state": False, "source_ref": found[0] if found else ".git"}],
            )
    if target.startswith(("https://github.com/", "https://gitlab.com/", "git@")):
        return (
            {"priority": 1, "surface": "source_repo", "status": "available", "evidence": f"Remote repo URL detected: {target}."},
            [{"id": "repo.clone-inspect", "domain_group": "project", "action_name": "inspect", "summary": "Inspect remote Git repository.", "mutates_state": False, "source_ref": target}],
        )
    return ({"priority": 1, "surface": "source_repo", "status": "unavailable", "evidence": "Target is not a source repo."}, [])


def probe_headless_binary(target: str, timeout_s: float) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    resolved = shutil.which(target) or (str(Path(target)) if Path(target).is_file() else None)
    if not resolved:
        return ({"priority": 2, "surface": "headless_binary", "status": "unavailable", "evidence": f"Executable not found: {target}."}, [])
    try:
        proc = subprocess.run([resolved, "--help"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s, shell=False, check=False)
        flags = sorted(set(re.findall(r"--[a-zA-Z0-9][a-zA-Z0-9-]*", proc.stdout + "\n" + proc.stderr)))[:12]
        return (
            {"priority": 2, "surface": "headless_binary", "status": "available", "evidence": f"Binary --help exit {proc.returncode}; flags: {flags[:5]}.", "probe_command": f"{resolved} --help"},
            [{"id": "binary.help", "domain_group": "system", "action_name": "info", "summary": f"Query binary CLI ({len(flags)} flags).", "mutates_state": False, "source_ref": f"{Path(resolved).name} --help"}],
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ({"priority": 2, "surface": "headless_binary", "status": "unavailable", "evidence": f"Binary probe failed: {exc}."}, [])


def probe_local_ipc(target: str, timeout_s: float) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    parsed = urllib.parse.urlparse(target)
    if parsed.scheme in {"ws", "wss", "tcp"} and parsed.hostname and parsed.port:
        try:
            with socket.create_connection((parsed.hostname, parsed.port), timeout=timeout_s):
                return (
                    {"priority": 3, "surface": "local_ipc", "status": "available", "evidence": f"IPC reachable at {parsed.hostname}:{parsed.port}."},
                    [{"id": "ipc.ping", "domain_group": "session", "action_name": "status", "summary": "Verify IPC connectivity.", "mutates_state": False, "source_ref": target}],
                )
        except OSError as exc:
            return ({"priority": 3, "surface": "local_ipc", "status": "unavailable", "evidence": f"IPC unreachable: {exc}."}, [])
    if target.startswith(("unix://", "\\\\.\\pipe\\")):
        return (
            {"priority": 3, "surface": "local_ipc", "status": "available", "evidence": f"IPC socket/pipe declared: {target}."},
            [{"id": "ipc.connect", "domain_group": "session", "action_name": "status", "summary": "Connect to local IPC socket/pipe.", "mutates_state": False, "source_ref": target}],
        )
    return ({"priority": 3, "surface": "local_ipc", "status": "unavailable", "evidence": "Not an IPC endpoint."}, [])


def probe_http_openapi(target: str, timeout_s: float) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if Path(target).is_file() and Path(target).suffix.lower() == ".json":
        try:
            doc = json.loads(Path(target).read_text(encoding="utf-8"))
            if "openapi" in doc or "swagger" in doc:
                return (
                    {"priority": 4, "surface": "http_openapi", "status": "available", "evidence": f"Local OpenAPI JSON ({len(doc.get('paths', {}))} paths)."},
                    [{"id": "api.inspect", "domain_group": "api", "action_name": "inspect", "summary": "Inspect OpenAPI schema.", "mutates_state": False, "source_ref": target}],
                )
        except (OSError, json.JSONDecodeError):
            pass
    if target.startswith(("http://", "https://")):
        headers = {"Accept": "application/json"}
        api_key = os.getenv("CLI_FORGE_TARGET_API_KEY", "").strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(target, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                return (
                    {"priority": 4, "surface": "http_openapi", "status": "available", "evidence": f"HTTP GET {resp.status}."},
                    [{"id": "http.health", "domain_group": "api", "action_name": "status", "summary": "Check HTTP/OpenAPI reachability.", "mutates_state": False, "source_ref": target}],
                )
        except urllib.error.URLError as exc:
            return ({"priority": 4, "surface": "http_openapi", "status": "unavailable", "evidence": f"HTTP probe failed: {exc}."}, [])
    return ({"priority": 4, "surface": "http_openapi", "status": "unavailable", "evidence": "Not an HTTP/OpenAPI target."}, [])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Probe software target across Surfaces 1-4.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--output", type=Path, default=Path("artifacts/01_surface_map.json"))
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    probes = [
        probe_source_repo(args.target),
        probe_headless_binary(args.target, args.timeout),
        probe_local_ipc(args.target, args.timeout),
        probe_http_openapi(args.target, args.timeout),
    ]
    ladder = [entry for entry, _ in probes]
    selected = next((e["surface"] for e, _ in probes if e["status"] == "available"), None)
    caps = next((c for e, c in probes if e["status"] == "available"), [])

    if selected is None:
        ladder.append({"priority": 5, "surface": "accessibility", "status": "skipped", "evidence": "Run scripts/probe_accessibility.py if Surface 5 fallback is approved."})
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"schema_version": "1.1.0", "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "target": {"name": args.name, "slug": slugify(args.name), "version": "unknown", "input_type": "desktop_process", "location": args.target, "host_os": detect_host_os()}, "probe_ladder": ladder, "selected_surface": "accessibility", "capabilities": []}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": False, "selected_surface": None, "output": str(args.output)}), file=sys.stderr)
        return 3

    input_map = {"source_repo": "repo_path", "headless_binary": "binary_path", "local_ipc": "ipc_endpoint", "http_openapi": "openapi_url"}
    artifact = {
        "schema_version": "1.1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target": {"name": args.name, "slug": slugify(args.name), "version": "unknown", "input_type": input_map[selected], "location": args.target, "host_os": detect_host_os()},
        "probe_ladder": ladder,
        "selected_surface": selected,
        "capabilities": caps,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "selected_surface": selected, "output": str(args.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
