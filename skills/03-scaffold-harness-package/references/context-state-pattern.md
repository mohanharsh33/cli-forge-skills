# Context-Isolated State Pattern

Construct one `HarnessContext` per invocation/REPL session, resolve paths via `Path.resolve()` inside `workspace_root`, reserve `stdout` strictly for JSON in `--json` mode, and map errors to exit codes `2/3/4/5/6`.
