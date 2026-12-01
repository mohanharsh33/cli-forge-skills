# CLI Forge Stage Gates and Routing Matrix

Every stage transition in `00-orchestrate-cli-forge` is strictly artifact-gated.
1. Always evaluate `source_repo`, `headless_binary`, `local_ipc`, and `http_openapi` before `accessibility`.
2. Activate Surface 5 only when Surfaces 1-4 are unavailable or explicitly approved.
3. Route Stage 06/07 failures to Stage 09 with a maximum retry budget of 3.
