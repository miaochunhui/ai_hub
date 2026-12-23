# Domain checklists (generic, not task-specific)
- **algorithm**: validate boundary/empty/duplicate inputs, maintain stable ordering/tie-breaking, check complexity and determinism, test examples plus adversarial small cases.
- **data-structures**: protect invariants (size, ordering, balancing, links/pointers), handle empty/single/limit cases, verify iterator/generator and mutation semantics, test repeated operations.
- **bugfix**: reproduce the visible failure first, fix the root cause rather than the symptom, preserve the public API, validate the specified error/exception behavior, rerun regression tests.
- **feature**: follow README/examples and defaults, match output/format exactly, handle missing/invalid options, keep changes scoped to the requested feature and tests.
- **migration**: preserve legacy behavior and data/config compatibility while adding the new form; handle defaults and invalid input; update required docs; test old/new paths.
- **config-migration**: validate parsing, precedence/defaults, unknown/invalid keys, error reporting, and round-trip/examples; keep secrets out of output; update documented config.
- **data-processing**: check empty/malformed/encoding/newline/precision/order cases, streaming vs memory behavior, duplicates/aggregation semantics, and deterministic output.
- **cli-tool**: check argument parsing, help/version, exit codes, stdout vs stderr, missing/invalid args, output formatting/casing/separators, and boundary inputs.
