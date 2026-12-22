# AIHub 30m 多题库（5 banks × 64 题 × k=5）正式评估报告

日期：2026-12-22 至 2026-12-23；评估口径：300s/题安全上限、每重复 1800s 全局 cap、7 臂 × 每臂 4 worker、固定 28 并发（4 workers/arm，单 bank 顺序运行；RPM 限制下不能同时 5 bank × 28 并发）；k=5；共 25 个 run、11,200 episodes。

## 1. 题库建设与验证

- 5 个独立 30m bank（A–E），每个 64 题 = 8 categories × 8；Bank A 为既有 64 题，Bank B–E 由 8 个 pi agent 按 category 并行生成（每 category 4 banks × 8 = 32 道新题）；
- 每题独立 fixture/prompt/visible+hidden tests/reference；标准库、无网络；生成器/自检脚本见 `ops/aihub-multibank/generators/`；
- 5/5 banks 经 AIHub `validate_dataset.py` 全量校验 64/64 passed（fixture visible/hidden fail、reference visible/hidden pass、protected unchanged、allowed scope only）；报告见 `ops/aihub-multibank/validation/`。

## 2. 可靠性与质量门

| Harness | 通过/计划 | 正确交付率 | Wilson 95% CI | 超时 |
|---|---:|---:|---|---:|
| pi | 1564/1600 | 97.75% | [96.90, 98.37]% | 0 |
| claude-code | 1561/1600 | 97.56% | [96.69, 98.21]% | 0 |
| opencode | 1566/1600 | 97.88% | [97.05, 98.48]% | 0 |
| antigravity | 1562/1600 | 97.62% | [96.76, 98.26]% | 0 |
| openworker | 1557/1600 | 97.31% | [96.40, 98.00]% | 0 |
| dsh | 1559/1600 | 97.44% | [96.54, 98.11]% | 11 |
| codex | 1564/1600 | 97.75% | [96.90, 98.37]% | 2 |

- 全部 7 臂聚合 Wilson 下界均 ≥95%，达到聚合可靠性门槛；但 **Bank C**（309–312/320，Wilson 下界 93.95%–95.15%）与 **Bank D**（290–298/320，Wilson 下界 86.93%–89.81%）显著更难，per-bank 可靠性不足以单独宣称 95% 保证；Bank D 7 臂均低于 95% 下界，Bank C 除 opencode 外均低于 95% 下界。

## 3. 相对排名与交付对比（SOTA 基线 pi）

| Challenger | 交付对比 SOTA胜/挑战者胜/平 | challenger 交付胜率 | 条件耗时比 (95% CI) | 结论 |
|---|---|---:|---|---|
| claude-code | 978/596/26 | 37.25% | 1.064× [0.984, 1.164] | pi 交付显著占优；条件耗时含 1 |
| opencode | 966/614/20 | 38.37% | 1.052× [0.964, 1.169] | pi 交付显著占优；条件耗时含 1 |
| antigravity | 1255/318/27 | 19.88% | 1.385× [1.312, 1.468] | pi 交付显著占优；条件耗时排除 1 |
| openworker | 1381/195/24 | 12.19% | 1.644× [1.512, 1.807] | pi 交付显著占优；条件耗时排除 1 |
| dsh | 1554/24/22 | 1.50% | 3.105× [2.922, 3.297] | pi 交付显著占优；条件耗时排除 1 |
| codex | 1563/11/26 | 0.69% | 6.077× [5.786, 6.400] | pi 交付显著占优；条件耗时排除 1 |

- pi 保持整体交付/可靠性基线；没有任何 challenger 在质量包容交付对比上优于 pi（挑战者胜率最高仅 38.37%）；
- 条件速度：claude-code 1.064× [0.984,1.164]、opencode 1.052× [0.964,1.169]，CI 包含 1，不能宣称 pi 条件速度显著领先；antigravity/openworker/dsh/codex 显著更慢。

## 4. 跨 bank / domain 排名稳定性（避免过拟合）

- per-bank mean-rank 排序：
  - Bank A: pi > claude-code > opencode > antigravity > openworker > dsh > codex
  - Bank B: opencode > pi > claude-code > antigravity > openworker > dsh > codex
  - Bank C: opencode > pi > claude-code > antigravity > openworker > dsh > codex
  - Bank D: pi > opencode > claude-code > antigravity > openworker > dsh > codex
  - Bank E: pi > claude-code > opencode > antigravity > openworker > dsh > codex
- pi 在 3/5 banks（A、D、E）条件速度第一，opencode 在 2/5 banks（B、C）第一；claude-code 未拿第一；
- Kendall τ：0.81–1.0；leave-one-bank-out 排序均为 pi > opencode > claude-code > antigravity > openworker > dsh > codex（说明聚合排序受各 bank 权重影响；单一 bank 排名会翻转）；
- 领域反转：claude-code / opencode 在 `cli-tool`、`config-migration`、`data-processing`、`migration` 的条件耗时低于 pi（例如 claude-code config-migration 0.893×、data-processing 0.892×、migration 0.936×；opencode 0.887×/0.938×/0.898×）；在 `config-migration`、`data-processing`、`migration` 的交付胜率也超过 50%；
- 因此 **不存在跨全部 bank/domain 的稳定条件速度 SOTA**；报告只能称 pi 为聚合交付/可靠性基线，并在 domain/bank 层面报告局部反转。

## 5. 失败与限制

- 11,200 episodes 中 267 个失败（2.4%），13 个超时（dsh 11、codex 2）；0 run_error、0 verify_error；
- 失败按 bank：A 6、B 9、C 70、D 177、E 5；按 category：config-migration 80、migration 49、algorithm 42、feature 42、cli-tool 24、data-structures 19、data-processing 9、bugfix 2；
- 失败集中在新增题库（尤其 C/D），说明新题库难度与 domain 分布不同；没有把失败排除，均计入正确交付率与质量包容交付对比；
- 限流：初次 5 bank ×2 workers/arm=70 并发触发 ModelHub RPM 429，该 pilot 全部作废归档 `invalid-pilot-429/`；正式评估固定 28 并发、单 bank 顺序运行（无法真正 5-bank 同时并行，受 RPM 限制）；
- 单题 300s 安全上限；100m 6000s 为已接受超长例外，不参与 30m 排名。

## 6. 证据

- 工作根：`/hf3fs-jd/data/tmp/aihub-30m-banks-20261222/`（题库）、`/hf3fs-jd/data/tmp/aihub-multibank-20261222/`（25 run 结果、日志、comparison.json）；
- 共享：`/hf3fs-jd/shared/aihub/aihub-30m-banks-20261222.tar.gz`（5 banks 题库）、`/hf3fs-jd/shared/aihub/aihub-multibank-30m-20261222/`（报告、comparison、25 run summary/results、日志、验证报告）；
- 仓库：`ops/aihub-multibank/`（report.md、comparison.json、analyze_multibank.py、generators/、validation/）。

