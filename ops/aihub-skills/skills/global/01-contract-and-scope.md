# 1. Contract first, minimal scope
- Read the task prompt/README and visible tests before editing; identify the deliverable, public API, allowed paths, prohibited changes, and required test command.
- Change only the allowed files; never edit tests, fixtures, or protected files; add no third-party dependencies; do not use subagents/workflows or network access.
- Make the smallest correct change that satisfies the documented contract; preserve existing behavior and interfaces unless the task explicitly asks to change them.
- If the specification is ambiguous, prefer the behavior shown by README/examples and existing conventions; do not guess benchmark-specific hidden checks.
