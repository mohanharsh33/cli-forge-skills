# Surfaces 1-4 Backend Bridge Patterns
- Surface 1: Lazy SDK import, redirect stdout noise to stderr.
- Surface 2: `subprocess.run(argv_list, shell=False, timeout=..., encoding="utf-8")`.
- Surface 3: Bounded socket/pipe timeout with structured JSON-RPC error mapping.
- Surface 4: BYOK auth read strictly from `os.getenv(...)`.
