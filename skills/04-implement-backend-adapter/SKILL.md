---
name: 04-implement-backend-adapter
description: Implements authentic real-backend execution adapters inside the scaffolded CLI harness for Surfaces 1-4 (source SDK, headless binary, local IPC, HTTP/OpenAPI) or Surface 5 semantic OS Accessibility trees (Windows UIA, macOS AXUIElement, Linux AT-SPI2). Use as Stage 4 of CLI Forge. Do NOT fake or reimplement target app logic in Python; bridge the real software.
license: MIT
compatibility: Works across Gemini Skills, Claude Code, OpenAI Codex, Cursor, GitHub Copilot, and Gemini CLI.
metadata:
  author: "Harsh Mohan (mohanharsh33)"
  version: "1.1.0"
  pack: "pack-core"
  pipeline-stage: "04-integrate"
---

# Implement Backend Adapter

Wire authentic real-backend execution inside `src/<package_name>/adapters.py` using [Backend Bridge Patterns](./references/backend-bridge-patterns.md) and [Accessibility Bridge Patterns](./references/accessibility-bridge-patterns.md).

## Fail-Closed Rule

Never substitute mock outputs or fake Python reimplementations; raise `BackendFailure` or `PermissionFailure` with actionable JSON remediation.
