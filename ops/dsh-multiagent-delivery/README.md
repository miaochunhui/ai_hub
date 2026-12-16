# dsh-multiagent-delivery

用途：承接从 DSH 单级 harness 调度优化迁移来的**交付时间验收闸门**与行为测试：用合成夹具验证「短任务自适应策略（零扇出/零轮询/零阻塞等待）」相对「固定 16 路扇出」的墙钟优势、正确性和可观测字段完整性。它对应 AIHub 规划中第 4.8 节（资源禀赋感知的子任务编排与整体交付时延优化）的**叶子级 harness 验收模式**；AIHub 的多级调度与 §4.8 仍为设计 N，本目录不实现 AIHub 调度器，也不宣称多级调度已经实现或测速。

## 用法

仅用 Python 3.10+ 标准库，从仓库根执行：

```bash
# 运行迁移后的硬性验收/行为测试（unittest）
python3 -B -m unittest discover -s ops/dsh-multiagent-delivery/tests -p 'test_*.py' -v

# 用合成夹具跑验收闸门；PASS 时输出 DSH_MULTIAGENT_DELIVERY verdict=PASS，失败退出非 0
python3 -B ops/dsh-multiagent-delivery/policy_gate.py --selftest
python3 -B ops/dsh-multiagent-delivery/policy_gate.py --manifest ops/dsh-multiagent-delivery/fixtures/synthetic_manifest.json

# 保持 AIHub 页面工程校验
python3 -B ops/opensource-deploy/gen_ai_pages.py --selftest
python3 -B ops/opensource-deploy/gen_ai_pages.py --check
python3 -B ops/opensource-deploy/gen_shell_pages.py --check
```

`fixtures/synthetic_manifest.json` 是**人工合成**的夹具，不是生产实测；测试使用真实的标准库 `unittest` 断言，不依赖外部模型、网络、会话、凭据或内部主机。

## 输入契约（manifest v1）

表 1：`aihub.delivery-policy-gate.v1` manifest 字段（口径：离线归一化实验记录；一个 arm 可含多次独立 run）。

| 字段 | 口径 |
|---|---|
| `arms.adaptive[]` | 自适应 arm 的运行记录；必须 `scheduler_tasks=0`、`root_poll_calls=0`、`root_wait_agent_calls=0`、`completed=true`、`retries=0` |
| `arms.fixed_fanout[]` | 固定扇出对照 arm；`scheduler_tasks` 至少为 `target_tasks`，`completed=true`、token 完整、`retries=0` |
| `wall_seconds` | 单次 run 的墙钟秒数；跨 run 比较用各自 arm 的均值 |
| `root_step_seconds` | 根 agent 自身 step-active 秒数（含工具/API 等待，非纯 CPU）；用于观测与防回归 |
| `root_poll_calls` | 根 agent 的 `list_agents` + `job_output` + `scheduler_task` 调用数 |
| `root_wait_agent_calls` | 根 agent 的 `wait_agent` 调用数（阻塞等待，单列） |
| `scheduler_tasks` | 该 run 创建的调度任务数；adaptive 必须为 0，fixed_fanout 至少 `target_tasks` |
| `tokens_found` / `tokens_total` | 验收事实抽取的命中数/总数，均须等于 `expected_tokens` |
| `retries` | LLM/任务重试次数，必须为 0 |
| `required_speedup` | 默认 2.0：adaptive 均值墙钟须小于 fixed_fanout 均值 / `required_speedup` |
| `observability` | 声明的必要观测字段；缺任一字段即 FAIL |

## 背景与迁移边界

- 迁移来源是 DSH 单级内部 multiagent 调度的交付策略工作：prompt 约束、`root-turn` 观测指标、独立硬性验收闸门。原工作位于私有 DSH 运维仓库；本目录只保留可公开、可离线复现的验收逻辑和行为测试。
- **已迁移**：硬性闸门的判定逻辑、正/负行为测试、合成 manifest 夹具。
- **未迁移**：依赖私有 DSH 插件源码的单测、DSH Web/session API 客户端、真实会话/主机/凭据/原始实验数据和在线采集脚本；它们不应进入这个公开内容仓。
- 与 AIHub 的接口：AIHub §4.8 要求每个子任务有独立验收器、可重放证据和相对基线的 makespan/质量/成本配对比较。本工具只覆盖其中「单级叶子 harness 的短任务自适应扇出验收」这一小块契约，并明确不验证多级 DAG 调度、HEFT/oracle 下界、预算/lease、审批重放或质量非劣。
- 后续若在 AIHub 增加多级调度测试，应在此之上新建独立测试，不要把本工具的合成结果当作多级调度性能证据，也不要修改 `ai-content/aihub.md` 的“设计 N，未实现”状态。
- 候选模块的安装/构建/最小运行验证摘要见 [VERIFICATION.md](VERIFICATION.md)；AIHub 集成选型与改造清单见 [../aihub-integration/README.md](../aihub-integration/README.md)。
