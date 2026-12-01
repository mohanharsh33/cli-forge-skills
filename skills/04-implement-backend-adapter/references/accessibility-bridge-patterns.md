# Surface 5 Semantic Accessibility Bridge Patterns
1. Run OS permission preflight (Windows UIA / macOS AXUIElement / Linux AT-SPI2).
2. Check `modal_guard: true` before invoking controls.
3. Resolve `selector_chain` semantically with explicit `timeout_ms` (zero pixel coordinates).
4. Honor `dry_run_behavior: "resolve_only"`.
