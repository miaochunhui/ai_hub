# Soft-skill guidance (general work principles)
These are generic working methods distilled from agent delivery logs. They are not task answers; never memorize task IDs, fixtures, or hidden checks. If this guidance conflicts with a task's README/prompt, the task contract wins.

# 1. Contract first, minimal scope
- Read the task prompt/README and visible tests before editing; identify the deliverable, public API, allowed paths, prohibited changes, and required test command.
- Change only the allowed files; never edit tests, fixtures, or protected files; add no third-party dependencies; do not use subagents/workflows or network access.
- Make the smallest correct change that satisfies the documented contract; preserve existing behavior and interfaces unless the task explicitly asks to change them.
- If the specification is ambiguous, prefer the behavior shown by README/examples and existing conventions; do not guess benchmark-specific hidden checks.
# 2. Time budget and batching (project-level work)
- Treat the whole project as a time-boxed delivery: read only the relevant task files/tests, batch related reads and simple edits, and avoid repo-wide searches or repeated full test runs that add little information.
- For many independent tasks, finish one task's core change and its targeted checks before moving on; do not over-engineer or explore unrelated modules.
- Prefer a working minimal implementation plus targeted edge checks over broad rewrites; re-run only the affected tests after each edit.
- When the required visible tests pass and the diff is clean, finish promptly with a concise summary of files changed and tests run.
# 3. Edge cases, errors, and exact output
- Translate the contract into a short checklist of boundary cases: empty/None/zero/negative, duplicates, Unicode/whitespace, malformed input, limits, and ordering.
- Honor specified exception types/messages and return values; do not silently normalize, strip, sort, or reformat data unless the contract requires it.
- Match documented output formats, widths, casing, separators, and examples exactly; verify both a normal case and at least one edge case locally (without modifying tests).
- Preserve determinism and stable ordering where required; for I/O, handle encoding/newlines/streaming as specified.
# 4. Verify before finishing
- Run each task's required visible test command after the final edit; also run focused checks for the edge cases identified above.
- Inspect the final diff for accidental edits outside allowed paths, protected files, or unrelated formatting.
- If a check fails, fix the root cause and rerun the affected check; do not claim passing tests that were not run.
- End with a concise delivery summary: what changed, what was tested, and any remaining uncertainty.
# Domain checklists (generic, not task-specific)
- **algorithm**: validate boundary/empty/duplicate inputs, maintain stable ordering/tie-breaking, check complexity and determinism, test examples plus adversarial small cases.
- **data-structures**: protect invariants (size, ordering, balancing, links/pointers), handle empty/single/limit cases, verify iterator/generator and mutation semantics, test repeated operations.
- **bugfix**: reproduce the visible failure first, fix the root cause rather than the symptom, preserve the public API, validate the specified error/exception behavior, rerun regression tests.
- **feature**: follow README/examples and defaults, match output/format exactly, handle missing/invalid options, keep changes scoped to the requested feature and tests.
- **migration**: preserve legacy behavior and data/config compatibility while adding the new form; handle defaults and invalid input; update required docs; test old/new paths.
- **config-migration**: validate parsing, precedence/defaults, unknown/invalid keys, error reporting, and round-trip/examples; keep secrets out of output; update documented config.
- **data-processing**: check empty/malformed/encoding/newline/precision/order cases, streaming vs memory behavior, duplicates/aggregation semantics, and deterministic output.
- **cli-tool**: check argument parsing, help/version, exit codes, stdout vs stderr, missing/invalid args, output formatting/casing/separators, and boundary inputs.
