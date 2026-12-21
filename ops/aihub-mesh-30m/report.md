# 两层架构 LLM mesh（pi child）× 标准 30m benchmark — 与 SOTA pi 对比

## Protocol
- 标准 30m 档：64 个 fast 任务（8 类×8），120s/题，1800s cap，4 worker，`modelhub/deepseek-flash` max，同一独立 verifier，k=3。
- task prompt 原样保留（含 `Do not use subagents or workflows`）；两层架构使用 pi 作为 child harness（`--child-arm pi --preserve-constraints`）。
- SOTA 方案：本轮同协议独立复测 `pi`；已发布七臂公平 30m SOTA 参考（7 臂并行、4 worker/臂、28 并发、k=3）。

## Results
| 方案 | 3 次 makespan（s） | 均值 | 通过 | Quality | 3/3 质量门 |
| --- | --- | ---: | ---: | ---: | --- |
| SOTA pi（同协议 k=3） | 145.19 / 183.16 / 168.93 | **165.76s** | 192/192 | 5.00 | 是 |
| 两层架构 LLM mesh（pi child） | 319.52 / 274.2 / 286.02 | **293.25s** | 190/192 | 4.9965 | 否（r2 64/64，r1/r3 63/64） |

- Mesh / pi mean makespan ratio: **1.77x**（mesh 更慢）。
- Mesh 均值开销：planner 24.473s、setup 79.18s、dispatch 189.344s、supervisor 合计 67.116s；attempts 65/64/65。
- 失败：r1 与 r3 均为 `log-summary` 隐藏测试失败（Q4.67），各重试 1 次仍失败；r2 64/64 Q5。
- 已发布 30m SOTA 参考：pi 157.4s、claude-code 181.5s、antigravity 183.7s、opencode 187.5s、OpenWorker 307.7s、dsh 441.9s、codex 732.6s（七臂 28 并发；仅 claude-code 3/3 64/64；pi 64/63/64）。

## When the two-layer LLM mesh is more effective
- **长任务/困难任务**：30m fast 任务单题约 6–10s（p50），mesh 额外开销约 127s/批（setup 79s + planner 24s + supervisor 67s）；在 100m/hard 单题可达 1800s 时，约 150s 编排开销占比 <10%，监督/重试/分解的收益才可能覆盖开销。
- **失败可恢复/可操作**：对超时、未完成、可见测试失败、子 harness 不稳定等可由重试/重试提示修复的失败，supervisor 重试有价值；30m 的失败是隐藏测试不匹配，盲重试无法修复（2 次重试都失败）。
- **任务可分解 / 超出单 session 容量**：30m 的 64 个任务互相独立，mesh 仍是 1 task=1 package，没有任务内分解收益；多模块大任务可拆成独立子包并行执行，缩短关键路径，并能突破单 session 上下文/子代理上限。
- **异构 child 路由与 fallback**：pi 最快但并非所有任务 100% 通过（已发布 30m pi 64/63/64，claude-code 3/3 64/64）；mesh 可把易错任务（如 log-summary）路由给 claude-code/OpenWorker 或用不同 child 重试，属于质量/可靠性收益；纯 pi child 无法体现。
- **并发/配额与规模**：标准协议每臂 4 worker 下 mesh 无速度优势；若允许更高并发、任务可拆分、或 child 运行时间长，调度/并行收益才显现。更多任务只摊薄 planner 固定成本，setup/supervisor 仍按任务线性增长（30m 约 2.3s/任务）。
- **不值得用**：短、简单、单 harness 已接近/达到 100% Q5 且失败不可恢复的饱和任务；严格延迟/成本敏感；任务不可分解、无异构 fallback、固定 4 worker 的场景。

## 结论
两层架构使用 pi child 后，30m 仍比同协议 SOTA pi 慢 1.77× 且通过率略低（190/192 vs 192/192，Q4.9965 vs 5.0），无速度或质量优势；但相对上一轮 10m + DSH child（3.17×），换 pi child 与大任务量后差距明显缩小。它的价值不在 30m fast 饱和任务上，而在长任务、可分解任务、可恢复失败和异构 child 路由场景；要提升需 lazy supervisor（仅失败时调用）、并行 setup、简化 planner、增加 claude-code/OpenWorker fallback，并在 100m/hard 上验证。
