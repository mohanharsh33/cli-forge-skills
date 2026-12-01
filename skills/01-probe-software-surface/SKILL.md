---
name: 01-probe-software-surface
description: Probes a target software repository, compiled binary, local IPC/WebSocket daemon, OpenAPI service, or desktop GUI process across the 5-Surface Priority Ladder and emits a validated artifacts/01_surface_map.json. Use as Stage 1 of CLI Forge discovery. Do NOT design CLI flags or scaffold code; use 02-design-command-contract next.
license: MIT
compatibility: Requires Python 3.12+ (standard library only). Surface 5 uses OS-native PowerShell UIA, macOS osascript, or Linux AT-SPI2.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "01-discover"
---

# Probe Software Surface

Fingerprint the highest-determinism automation surface available for a target application and emit a schema-compliant `artifacts/01_surface_map.json`.

## Prerequisites

- Target location is known (repo path, binary path, IPC endpoint, OpenAPI URL/file, or running process name).
- Output schema reference is at [Surface Map Schema](./assets/surface-map.schema.json).

## Procedure

1. Run `python scripts/probe_surface.py --name "<App Name>" --target "<path-or-url>" --output artifacts/01_surface_map.json`.
2. Only if Surfaces 1-4 are unavailable and desktop fallback is approved, run `python scripts/probe_accessibility.py --process "<process-name>" --surface-map artifacts/01_surface_map.json --reason "<why surfaces 1-4 are unavailable>"`.
3. Enrich `capabilities` from observed evidence only and validate against `./assets/surface-map.schema.json`.

## Gotchas

- Never record `(x, y)` pixel coordinates in Surface 5 snapshots.
- Never skip Surfaces 1-4 when a CLI or local API exists.

## Fail-Closed Rule

If all 5 surfaces return `"unavailable"` or `"permission_denied"`, halt immediately and surface `probe_ladder` evidence.
