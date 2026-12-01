# Failure Triage & Surgical Patch Matrix

| Rule / Failure Type | Root Cause | Minimal Surgical Fix |
| :--- | :--- | :--- |
| `forbid_shell_true` | String shell command in `subprocess.run` | Convert to explicit `list[str]` argv and set `shell=False` |
| `enforce_defusedxml` | `xml.etree.ElementTree` import | Replace with `defusedxml.ElementTree` |
| `forbid_module_globals` | Top-level mutable dict/list/set | Move into `HarnessContext` dataclass field |
| `enforce_utf8_io` | `open(...)` without encoding | Add `encoding="utf-8"` |
| `json_stdout_purity` | `print()` or library stdout leak | Route diagnostics to `sys.stderr` or wrap library call in `redirect_stdout(sys.stderr)` |
| `forbid_pixel_coordinates` | `pyautogui` / `(x, y)` click | Replace with semantic UIA / `AXUIElement` / AT-SPI2 pattern call |
| `enforce_accessibility_timeout` | Unbounded UI wait loop | Add `time.monotonic()` deadline from `timeout_ms` |
| `enforce_modal_guard` | Missing modal dialog check | Inspect top-level modal windows and raise `BackendFailure` if blocked |
