# 3. Edge cases, errors, and exact output
- Translate the contract into a short checklist of boundary cases: empty/None/zero/negative, duplicates, Unicode/whitespace, malformed input, limits, and ordering.
- Honor specified exception types/messages and return values; do not silently normalize, strip, sort, or reformat data unless the contract requires it.
- Match documented output formats, widths, casing, separators, and examples exactly; verify both a normal case and at least one edge case locally (without modifying tests).
- Preserve determinism and stable ordering where required; for I/O, handle encoding/newlines/streaming as specified.
