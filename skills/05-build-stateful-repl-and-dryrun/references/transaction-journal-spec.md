# Transaction Journal and Modal-Guard Specification
- Write state atomically via `<state_file>.tmp` -> `replace()`.
- Disable interactive prompts when `not sys.stdin.isatty()`.
- Create rollback snapshots before destructive commands.
- Enforce window-focus and modal guards before mutating Surface 5 actions.
