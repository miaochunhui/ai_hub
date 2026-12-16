# AIHub continuation handoff pointer

**Status: paused.** Current `main` contains the harness-of-harnesses contract layer; the multi-level AIHub scheduler is still design N and not implemented.

- Current main HEAD: `407d588896463788f28b6e05dbd3e3df51184bcc` (origin/main at handoff time).
- Primary code: `ops/aihub-harness-contract/` (stable `Harness` protocol + replacement checks, 9 tests) and `ops/dsh-multiagent-delivery/` (leaf policy gate).
- Architecture/roadmap: `ops/aihub-integration/README.md`; verification summary: `ops/dsh-multiagent-delivery/VERIFICATION.md`.
- The complete internal handoff — including original-host paths, verification artifacts, GitHub source archives and exact next-step commands — is in the private GitLab repository `mch/aihub-vendor`, branch `handoff-20261216`, file `HANDOFF.md`. New machines should clone that branch together with this repository.
- Do not use the GitHub mirror as the authoritative source; pull `mch/ai_hub` from GitLab.

Read the vendor `HANDOFF.md` before continuing. It records the current goal (harness of harnesses), completed commits, verified module results, known blockers, and the next-session work order.
