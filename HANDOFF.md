# AIHub continuation handoff pointer

**Status: paused.** Current `main` contains the harness-of-harnesses contract layer; the multi-level AIHub scheduler is still design N and not implemented.

- **The detailed handoff is the AIHub child page** `https://docs.ai4everyone.top/projects/opensource/aihub/handoff/index.html` (`17 交接与继续开发（新机器）`), linked from the 2-page A4 AIHub overview. It records the GitLab clone commands, 3FS data locations, current status, next steps and known blockers.
- Primary code: `ops/aihub-harness-contract/` (stable `Harness` protocol + replacement checks, 9 tests) and `ops/dsh-multiagent-delivery/` (leaf policy gate).
- Architecture/roadmap: `ops/aihub-integration/README.md`; verification summary: `ops/dsh-multiagent-delivery/VERIFICATION.md`.
- The complete internal handoff and GitHub source archives are in the private GitLab repository `mch/aihub-vendor`, branch `handoff-20261216`; clone it together with this repository. Data is on 3FS under `/hf3fs-jd/data/tmp/`; do not depend on hadoop6 local working trees.
- Do not use the GitHub mirror as the authoritative source; pull `mch/ai_hub` from GitLab.

Read section 17 of the page and `aihub-vendor/HANDOFF.md` before continuing.
