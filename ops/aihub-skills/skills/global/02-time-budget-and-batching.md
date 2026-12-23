# 2. Time budget and batching (project-level work)
- Treat the whole project as a time-boxed delivery: read only the relevant task files/tests, batch related reads and simple edits, and avoid repo-wide searches or repeated full test runs that add little information.
- For many independent tasks, finish one task's core change and its targeted checks before moving on; do not over-engineer or explore unrelated modules.
- Prefer a working minimal implementation plus targeted edge checks over broad rewrites; re-run only the affected tests after each edit.
- When the required visible tests pass and the diff is clean, finish promptly with a concise summary of files changed and tests run.
