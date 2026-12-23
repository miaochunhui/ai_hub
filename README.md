# AIHub（ai_hub）

**定位**：本仓库是 AIHub 计划与其 model×harness 生态研究的公开资料与页面工程仓，包含三份长篇中文研究报告、一个零依赖的确定性静态页生成器，以及面向公开站点发布系统的页面元数据。AIHub 在材料中被定义为一个独立第三方的 model×harness 任务完成评测与路由控制面（能力护照、组合评测、路由调度与复现证据，以及受测矩阵与合同 SLA 内的可验证替换、导出和回滚）；核心问题是“在给定任务与真实约束下，哪个组合能最快、最好地完成任务”；AI 费用相对交付成果价值可忽略，合规不作为核心约束（相关许可/合规资料仅作背景附录）；**本仓库不包含可投产的 AIHub 产品实现、在线服务、SDK、模型权重或生产部署**；`ops/` 下包含离线验证的 P0 叶子 adapter 与 P1 最小控制面参考实现（非生产级调度器）。文中的路线图、市场、客户、价格与财务数字均为规划假设，不构成承诺、报价或投资建议。

**关键词**：AIHub、model×harness、模型×运行框架、模型网关、模型路由、推理引擎、智能体运行框架（harness）、编码 Agent、沙箱、评测治理、能力护照、模型许可合规、数据主权、私有化部署、开源生态调研、竞品分析、商业计划；English: AIHub, model×harness, LLM gateway, model router, inference serving, agent harness, coding agent, sandbox, evaluation and governance, capability passport, licensing compliance, sovereign deployment, open-source ecosystem research, competitive analysis, business plan.

## 三页

表 1：三页内容与生成结果（口径：AI 主页面与 AIHub 六个详细子页合计按 2026-12-05 仓库内容统计，2026-12-18 新增《竞品分析》子页与 OpenWorker 实测；AIHub 于 2026-12-16 追加模块级验证段与第 17 章交接，2026-12-17 将 AIHub 主页面压为 2 页 A4 总览并把详细章节拆到五个子页，2026-12-18 将第 7 章竞品分析拆到独立的《竞品分析》子页并新增第 18 章 OpenWorker 实测（表 38），随后将《竞品分析》拆为 1 个导读 + 27 个子页，并将战略、架构、商业、治理、交接全部按 ≤2 页 A4 拆为子页（AIHub 共 132 页；全部 AIHub 页面经 Chrome print-to-PDF 实测 ≤2 页 A4，module.json 升至 2026-12-20），并修正 AIHub 价值主张：以最快最好完成任务为核心，成本与合规不作为核心约束；新增 DSH 首版评测基线（3 个编码任务 3/3 通过、总墙钟 38.672s，页面 `aihub/architecture/baseline/index.html`，复现代码 `ops/aihub-baseline/`）与 SOTA benchmark 调研/质量标准 v1（页面 `aihub/architecture/benchmarks/index.html`，研究数据归档在 3FS），并新增 30 分钟快速基准 v1（页面 `aihub/architecture/benchmark-30min/index.html`，数据在 3FS `/hf3fs-jd/data/tmp/aihub-benchmark-30min-v1/`，代码 `ops/aihub-benchmark/`；64 个去重任务（8 类×8，1 次/任务）；DSH 实测 64/64 执行、63/64 通过（98.44%）、makespan 1685.517s（28.09 分钟，≤30 分钟上限）；唯一失败 migration-04 经查为隐藏测试字面 token 断言过严，已修复并重校验 64/64、定向重跑通过（Q 5.0）；原始完整 run 质量门记录保留为失败；参考解验证 64/64 通过）；并完成六臂并行测试（pi/opencode/claude-code/dsh/codex/antigravity ×64 任务=384 episodes，总墙钟 733.559s、380/384 通过；页面 `aihub/architecture/benchmark/sixarm/index.html`）与交叉验证（vs harness.html v032；页面 `aihub/architecture/benchmark/sixarm/crossvalidation/index.html`）；四档运行时基准：3m（旧 smoke 8 题，DSH 实测 149.469s）、10m（24 题 fast 子集，按历史耗时校准约 578s）、30m（旧 fast 64 题，DSH 实测 1685.517s）、100m（88 题 = fast 64 + hard 24，分量实测合计 5651.8s≈94.2min，估算 ~95–99min，未端到端实跑）；hard 24 题历史 k=2 DSH 实测 44/48（91.67%）保留在 `aihub/architecture/benchmark/hard/index.html`；四档运行时基准为 3m（L0）、10m（L1）、30m（L2）、100m（L3）（旧 smoke/fast/hard 任务包分别并入/映射，100m = fast 64 + hard 24）；注册表 `ops/aihub-benchmark/tiers.json`；基准统一入口 `aihub/architecture/benchmark/index.html`，同步 P1 最小控制面离线验证状态与 §4.8 未实现边界；harness 与 model 两页仍为 2026-12-04；AIHub front matter 的 asof 为 2026-12-18）

| 页面 | Markdown 唯一源 | 生成结果 | 内容与规模 |
| --- | --- | --- | --- |
| AIHub 商业计划 | `ops/opensource-deploy/ai-content/aihub.md` | `docs/opensource/aihub/index.html` | 独立第三方 model×harness 任务完成评测与路由控制面的商业与技术计划：核心问题是在给定任务与真实约束下哪个组合能最快、最好地完成任务；AI 成本相对交付成果价值可忽略，合规不作为核心约束（相关许可/合规资料仅作背景附录）；定位与边界、参考架构与资源禀赋感知的子任务调度、产品矩阵与版本门、客群（toG/toM/toB/toC）、竞品、定价与单位经济、GTM、开源与许可策略、合规与数据主权背景资料、组织与财务情景、风险与退出；AIHub 共 132 页：1 个总览 + 6 个一级详细子页（战略、架构、商业、治理、竞品分析、交接）及其全部子页（战略 12、架构 39、商业 19、治理 15、交接 3；竞品分析 1 导读 + 27 子页）；所有页面均按 ≤2 页 A4 组织并经 Chrome 实测；合计 18 个章节、38 张命名表（部分表跨续页展示） |
| harness 深度调研 | `ops/opensource-deploy/ai-content/harness.md` | `docs/opensource/ai/harness/index.html` | 60 个去重开源项目矩阵与分层对比：编码 Agent CLI/IDE、通用框架、平台、编排、沙箱、协议、观测评测、模型接入数据面；12 个架构深拆、评测证据与可复现性、商业化与许可、安全供应链、AIHub 的 build/partner/integrate/compete 与适配器策略；8 个章节、18 张命名表 |
| model 深度调研 | `ops/opensource-deploy/ai-content/model.md` | `docs/opensource/ai/model/index.html` | 61 个去重项目：模型网关与路由、推理引擎与 serving、集群编排与 KV、模型仓库与制品格式、SDK 兼容层、评测与可观测、embedding/rerank、开源与国产模型生态；协议兼容矩阵、路由与成本、推理部署与显存、权重许可与供应链、市场与资本、AIHub 标准建议；13 个章节、28 张命名表 |

三页主入口与 AIHub 130 个页面均为自包含静态 HTML（内联 CSS、无 JavaScript、无外部资源依赖），支持相互跳转与 h2 目录；AIHub 主页面为 1 页 A4 导读，各一级页和子页均经 Chrome print-to-PDF 实测 ≤2 页 A4，详细内容经子页链接深度展开。表格按编号命名并带口径说明；页面中的“未核验”和首轮失败记录是被保留的内容，不是待删除的噪声。

## 目录结构

```text
.
├── README.md                      # 本文件
├── DEPLOYMENT.md                  # 发布契约：生成页、站点壳页、模块与 registry 约束
├── ops/opensource-deploy/
│   ├── gen_ai_pages.py            # 确定性页面生成器（仅 Python 标准库）
│   ├── gen_shell_pages.py        # 最小壳页生成器（本地链接校验与静态预览）
│   ├── ai-content/
│   │   ├── aihub.md               # AIHub 商业计划源
│   │   ├── harness.md             # harness 调研源
│   │   └── model.md               # model 调研源
│   ├── projects/                  # 三个项目卡片元数据（registry fragment 同源字段）
│   │   ├── harness-ai.json
│   │   ├── model-ai.json
│   │   └── harness-multilayer.json
│   ├── harness-ai-module/module.json
│   ├── model-ai-module/module.json
│   └── harness-multilayer-module/module.json
├── ops/dsh-multiagent-delivery/   # 从 DSH 单级调度迁移的交付策略硬性验收/行为测试（离线、合成夹具；非 AIHub 产品实现）
├── ops/aihub-harness-contract/    # harness-of-harnesses 接口契约、替换兼容性检查与合成测试
├── ops/aihub-adapters/            # 叶级 DSH/OpenHands Harness adapter、共享 descriptor、离线契约/真实 CLI 测试（P0；非多级调度器）
├── ops/aihub-control-plane/       # P1 最小控制面：schema/调度/治理/验收/证据/引擎 SPI/Temporal 适配/持久恢复（离线验证）
├── ops/aihub-integration/         # 模块验证结论与集成方案/改造清单（公开摘要；不含产品实现）
└── docs/opensource/
    ├── aihub/index.html           # 生成页：AIHub 2 页 A4 总览
    ├── aihub/strategy/index.html  # 生成页：AIHub 详细（战略/市场）
    ├── aihub/competitive/index.html # 生成页：AIHub 详细（竞品分析）
    ├── aihub/architecture/index.html # 生成页：AIHub 详细（架构/产品）
    ├── aihub/business/index.html  # 生成页：AIHub 详细（商业/运营/财务）
    ├── aihub/governance/index.html # 生成页：AIHub 详细（开源/合规/附录）
    ├── aihub/handoff/index.html   # 生成页：AIHub 详细（交接与继续开发）
    ├── ai/harness/index.html      # 生成页：harness 调研
    ├── ai/model/index.html        # 生成页：model 调研
    ├── index.html                 # 最小站点壳页（AI 板块入口与导航，本地校验用）
    ├── harness/                   # 关联 harness 页快照
    ├── harness/dsh/index.html
    ├── harness/multilayer/index.html
    ├── model-compare.html         # 关联模型对比页快照
```

- `ops/aihub-adapters/` 只提供 P0 叶子级 `Harness` adapter 与测试（当前为 DSH headless CLI 与 OpenHands SDK 两个后端；共享状态机包含并发/取消/脱敏 hardening），边界、测试命令与验证记录见下文与 `ops/aihub-adapters/README.md`；adapter 本身不是 AIHub 多级调度器或控制面，不提供预算账本/lease/审批、在线重规划或交付时延改善证据。
- `ops/aihub-control-plane/` 提供 P1 最小控制面参考实现与离线测试：七类 schema、DAG 编译/硬过滤/能力匹配/确定性 baseline 策略（仅 `capability_greedy` 与 `round_robin`，不是 HEFT/oracle）、预算账本/lease fencing/审批/幂等、结构化验收与 registry、追加式证据与本地 OTel 兼容 trace 元数据、ExecutionEngine SPI + Temporal 适配器、最小 submit/run 循环与单机 SQLite 持久恢复；边界、命令与证据见 `ops/aihub-control-plane/README.md`。公开 AIHub 总览与交接子页已于 2026-12-17 更新：写明 P1 最小控制面已实现并离线验证，§4.8 的完整生产级多级调度器、在线重规划与 P2 配对交付时延仍为设计 N（未实现/未测量）。
- Markdown 是内容唯一真源；`docs/opensource/` 中的三张 AI 页只能由生成器重出，禁止手改 HTML。
- `index.html`、`harness/`、`model-compare.html` 由 `gen_shell_pages.py` 生成最小导航壳页，只用于本地链接校验与静态预览；它们不是线上站点生产内容，也不进入发布模块（发布模块只声明 `ai/harness/index.html`、`ai/model/index.html`、`aihub/index.html` 三张生产页）。
- `*-module/module.json` 与 `projects/*.json` 是发布契约元数据：前者声明页面归属与 registry 卡片，后者是同一卡片的项目片段；两处 registry 字段必须保持一致。模块版本在内容或元数据变化时应递增。

## 构建与校验

要求 Python 3.10+，仅使用标准库，不需要联网。所有命令从仓库根执行：

```bash
# 1) 生成器与壳页校验/自测
python3 -B ops/opensource-deploy/gen_shell_pages.py --check
python3 -B ops/opensource-deploy/gen_ai_pages.py --selftest

# 2) 校验：渲染所有 AI 页面（含 AIHub 子页）并与仓内 HTML 逐字节比对（仅归一化页脚时间戳）
python3 -B ops/opensource-deploy/gen_ai_pages.py --check

# 3) 重出三张 AI 页（只写 docs/opensource 下的三个输出）
python3 -B ops/opensource-deploy/gen_ai_pages.py --write

# 4) 需要字节稳定的可复现构建时固定页脚时间
python3 -B ops/opensource-deploy/gen_ai_pages.py --write --now '2026-12-05 11:00:00 +08:00'
```

判定行形式为 `OPENSOURCE_AI_GEN verdict=PASS|FAIL|STALE ...` 与 `OPENSOURCE_AI_GEN_SELFTEST verdict=PASS ...`，失败时非零退出。`--check` 会把渲染结果与仓内全部 AI 页面（主页面 + AIHub 子页）比较并只对“最后修改”时间戳做归一化；其余任意字节差异、缺失目标或链接/锚点错误都会判失败。`--write` 默认写入当前时间，提交前可用 `--now` 固定时间得到可复现字节。

### 迁移的 DSH 单级交付测试

`ops/dsh-multiagent-delivery/` 承接从 DSH 单级内部 multiagent 调度迁移来的**离线硬性验收与行为测试**，用于验证短任务自适应扇出的行为契约；它不实现 AIHub 调度器，也不改变第 4.8 节“设计 N，未实现”的状态。

```bash
python3 -B -m unittest discover -s ops/dsh-multiagent-delivery/tests -p 'test_*.py' -v
python3 -B ops/dsh-multiagent-delivery/policy_gate.py --selftest
```

`DSH_MULTIAGENT_DELIVERY verdict=PASS|FAIL ...` 为闸门判定行；夹具人工合成，不含内部主机、会话、凭据或真实运行数据。当前 `ops/dsh-multiagent-delivery/tests` 为 12 项 unittest、`ops/aihub-harness-contract/tests` 为 9 项 unittest（2026-12-17 本机均通过；契约测试命令见 `ops/aihub-harness-contract/README.md`）。模块验证摘要见 `ops/dsh-multiagent-delivery/VERIFICATION.md`，集成方案与改造清单见 `ops/aihub-integration/README.md`。

### P0 叶级 adapter 离线测试

`ops/aihub-adapters/` 提供 DSH headless CLI 与 OpenHands SDK 两个叶子级 `Harness` adapter（共享 descriptor；细节与边界见 `ops/aihub-adapters/README.md` 第 9–10 节）。测试使用本地 OpenAI-compatible stub、fake DSH、已安装 DSH CLI + 本地 stub、OpenHands `TestLLM`/fake `Conversation` 与临时工作区，不配置真实模型凭据：

```bash
env -u OPENHANDS_MODEL -u OPENHANDS_API_KEY -u OPENHANDS_BASE_URL \
    -u DEEPSEEK_API_KEY -u OPENAI_API_KEY -u ANTHROPIC_API_KEY \
  python3 -B -m unittest discover -s ops/aihub-adapters/tests -p 'test_*.py' -v

bash ops/aihub-adapters/run_offline_tests.sh   # 依次运行系统 Python 与 Python 3.12 OpenHands venv 两阶段
```

2026-12-17 本机验证：系统 Python 阶段 `Ran 50 tests`、`OK (skipped=5)`（5 项为未安装 OpenHands SDK 时跳过的 OpenHands 用例）；Python 3.12 + `openhands-sdk` 1.71.1 venv 阶段 `Ran 50 tests`、`OK`；两个阶段退出码均为 0。50 项构成：契约 8、DSH adapter 12（含进程组/残留后代与脱敏用例）、DSH real 2、DSH real failures 4、OpenHands adapter 4、OpenHands hardening 11（含有界取消/收尾与脱敏用例）、OpenHands tool flow 1、状态机 hardening 8。

边界：adapter 仅实现并验证 DSH（已安装 `0.3.0-rc.2`；vendor 快照 `d87fa15e` 的 `0.3.0-rc.3` 系列未验证）与 OpenHands `1.71.1` 两个叶级 adapter；幂等表、事件与结果都在 adapter 实例的进程内存（进程内幂等，不是跨进程/跨重启持久幂等），进程重启或新建实例（包括切换 backend）后不持久；adapter 无 `close()`/`shutdown()`，run 与事件历史在实例生命周期内无上限驻留内存；只用本地 stub 模型，无真实模型凭据；两个 adapter 都不执行 `deadline_unix_s`，DSH 不读取 `budget_usd`，OpenHands 仅把 `budget_usd` 透传为 SDK `Conversation(max_budget_per_run=...)` 单次 run 上限，不构成预算账本/lease/fencing/审批；叶子 adapter 自身没有多级调度器/控制面、在线重规划或交付时延基准（P1 最小控制面另见 `ops/aihub-control-plane/`，仍非生产级多级调度器）。

### P1 最小控制面离线测试

`ops/aihub-control-plane/` 实现 P1 最小控制面参考层，包含 schema、调度、治理、验收/registry、证据、ExecutionEngine SPI 与 Temporal 适配器、最小控制面循环和 SQLite 持久恢复；详细规格、边界与引擎选型见 `ops/aihub-control-plane/README.md`。测试使用本地 fake harness、已安装 DSH + 本地 OpenAI-compatible stub，以及 3FS 上的单机 Temporal dev server/SQLite，无真实模型凭据、无外部网络/生产操作：

```bash
cd ops/aihub-control-plane
python3 -B -m unittest discover -s tests -v
```

2026-12-17 最终复核（系统 Python 3.14.4，主机存在已安装 DSH CLI 与 3FS 上的 Temporal CLI/venv；18:11:23–18:13:45 +08:00，证据 `/hf3fs-jd/data/tmp/aihub-p1-20261217/P1_FINAL3_EVIDENCE.md`）：从仓库根执行 `python3 -B -m unittest discover -s ops/aihub-control-plane/tests -p 'test_*.py' -v`，`Ran 333 tests in 131.285s`、`OK`，无跳过（333 条结果全部 ok）。13 个测试文件分项：schema 52、scheduler 52、governance 38、acceptance+registry 39、evidence 46、engine 20、Temporal fake 10、Temporal real 1、Temporal durable 8、StateStore 25、control plane 27、durable recovery 14、control plane + DSH e2e 1。前置条件缺失时 Temporal/DSH 集成用例按测试内条件跳过。模块根的 `cd ops/aihub-control-plane && python3 -B -m unittest discover -s tests -v` 发现同一组 13 个模块。

边界：执行引擎选用 Temporal，仅验证单机 `temporal server start-dev` + SQLite（无 Postgres/HA/多节点/TLS/认证或吞吐测试），且 `ExecutionEngine` 尚未接入 `ControlPlane`；Hatchet 因本机无 Docker/Postgres 且无远端 server 未运行（见 preflight）；AGT 未集成；没有 P2 HEFT/oracle 配对交付时延基准。最终复核覆盖的修复与限制：恢复层可对账追加式证据领先快照（仅已有前缀按规范化 JSON 逐条相等时补齐并持久化，不是原始字节比对；分歧/游标回退/快照领先证据均 fail-closed）与治理快照落后于 attempt 日志 outcome（以日志为准补记预算结算/释放与 lease release/cancel）；Temporal 审批决策持久在 workflow history：对已完成/已拒绝/冲突路径，重启后同决策重放幂等、冲突重放 `EngineConflictError`、进行中的 workflow 在审批后收到冲突 signal 会 fail-closed；已知限制 R1：已批准后被取消的 workflow 在全新 engine 上丢失持久审批决定（`query` 的 `approval_decision=None`，同决策/冲突重放均抛 `EngineStateError` 而非幂等 no-op/`EngineConflictError`），持久全局 idempotency-key 绑定仅在同一 Temporal 命名空间内有效且受 workflow retention 限制；预算账本按币种/最小单位精确校验（profile 与 subtask 必须一致，不做汇率换算），`require_budget_cap=False` 时零/未设预算可通过硬过滤；执行时对已设预算的 subtask，若 profile 单次成本 >0 且预占超过可用额度仍 fail-closed（未设预算不预占）。公开 AIHub 页面已更新为 P1 离线验证状态，§4.8 完整生产级多级调度与配对交付时延仍未实现/未证明。证据路径见 `ops/aihub-control-plane/README.md` 第 10.2 节与 `/hf3fs-jd/data/tmp/aihub-p1-20261217/`（`P1_FINAL3_EVIDENCE.md`、`p1-final3-results.json`、`p1-final3-logs/`；前一轮 `P1_FINAL2_EVIDENCE.md` 等保留）。

生成器会校验 front matter（title/lead 必填，description/asof 可选且 asof 为日期）、Markdown 子集、输入大小与控制字符；原始 HTML 一律转义，生成页审计拒绝 script/iframe/object/embed/link/img 等标签与外部资源；外部链接只允许 https 且拒绝内嵌凭据，拒绝绝对、越界、百分号编码的本地路径，并校验本地链接目标与锚点存在。**这些是结构与安全校验，不校验事实、价格、许可证或法律结论的正确性**；内容变更仍需人工核对来源。

## 内容口径与未核验项

**统一口径**：

- 三页主入口及 AIHub 六个详细子页均为公开证据快照：AIHub 的第 4、7 章按 2026-12-05 资料集成更新，2026-12-16 在 4.8 节追加模块级验证段、增加第 17 章交接入口，2026-12-17 将主页面压为 2 页 A4 总览、详细章节拆入五个子页，2026-12-18 将第 7 章竞品分析拆入独立的《竞品分析》子页并新增第 18 章 OpenWorker 实测（表 38），随后将《竞品分析》拆为 1 个导读 + 27 个子页，并将战略、架构、商业、治理、交接全部按 ≤2 页 A4 拆为子页（AIHub 共 132 页，全部经 Chrome print-to-PDF 实测 ≤2 页 A4），并同步 P1 最小控制面离线验证状态（AIHub 第 4.8 节的完整生产级多级调度器、在线重规划与配对交付时延仍为设计 N（未实现/未测量）；P1 最小控制面已实现并离线验证，页面明确其不是 §4.8 完整多级调度器或交付时延证据）；harness 与 model 两页仍为 2026-12-04 快照；`asof` 明确写在 front matter，页面不是实时数据库，数字会随外部页面变化而过期。
- 每张表必须有名称和编号（“表 N：…”），标题或表注写清统计口径、时点与来源性质；每个数字可追到公开来源或明确标注为规划假设。
- 外部事实只引用公开可访问的 https 页面；禁止内部路径、内部服务地址、凭据、token、私网信息或未公开数据进入内容。引用来源不等于背书，来源冲突时取官方原文/官方文档并标注差异。
- 未取得证据的单元格写“未核验”，保留首轮失败记录；更新时补充访问时间与新来源，不把失败改写成成功，不把近似值写成精确值。
- 生成器只负责格式与安全边界；事实核验、统计口径、许可判断和合规结论由维护者复核。

**已知未核验项与失败记录**：

- harness：60 个项目不是全量普查，星标不是质量排名；在没有独立 benchmark、源码安全审计或客户访谈的情况下，能力字段与商业判断来自公开文档和来源时点。GitHub 匿名 API 配额耗尽后，部分星数改用 Shields 徽章近似值（B 口径，四舍五入、无 pushed_at），仅作量级参考；许可字段优先取 LICENSE 原文/API，但 NOASSERTION、自定义许可与多目录混合许可仍需法务复核；收购、融资、价格与归档状态可能变化。
- model：61 个项目矩阵同样混合 GitHub API 精确值（A）与 Shields 徽章近似值（B）；首轮 GitHub API 配额耗尽（403/429）、raw 文件超时/403 等失败与未核验项集中保留在第 13 节表 28。价格、融资、估值与市场规模是来源时点口径，市场规模按公式与三档假设估算，不是事实；许可证摘要不构成法律意见，代码、权重、数据集、API 条款与可接受使用政策必须分开核验。
- AIHub：所有市场、客户、价格、财务、融资与里程碑数字是规划假设或情景推演，不是已签合同、收入指引或投资建议；合规、认证、评估与授权是目标而非现有资质，readiness 不等于 authorization；法律、税务、出口、数据保护与许可证结论需持证专业人士复核。AIHub 新增控制面竞品内容资料时点为 2026-12-05：四个控制面产品未安装实测，GitHub API/raw 访问受限、许可证实体与版本冲突、软件包级许可边界等未核验项已按 A/B/C/N 在正文保留；无公开价格数字时不推断价格。2026-12-18 的 OpenWorker 实测是单机、本地 CLI 与 `deepseek-flash` 模型代理验证，不属于上述四个控制面产品，也不是官方 vendor 账号/模型验证、安全审计或性能 benchmark。
- 主页面与 AIHub 子页不包含独立复现的模型/agent benchmark 结果，也没有对任何第三方项目做源码安全审计；引用项目的性能、定价、融资和维护状态均按其来源时点理解。

## 来源、第三方权利与许可证注意

来源索引保留在正文中：AIHub 主要公开来源见表 34；harness 来源表见第 8 节；model 来源、术语与未核验记录见第 13 节表 26–28。第三方项目名称、商标、代码、文档、模型权重、数据集与服务条款归各自权利人；本仓不包含第三方源码、权重或数据集，页面只做公开资料的摘要、比较与评论，引用不代表背书或认证。

页面中的许可证名称、义务摘要与合规分类是研究性整理，不是法律意见；不同许可证版本、混合许可目录、模型权重许可、数据集许可、API 服务条款与可接受使用政策需分别核对官方原文。使用、集成或再分发任何第三方项目/模型前，请以其官方 LICENSE、模型卡、NOTICE 与服务条款为准。

**本仓库自身授权**：截至本版仓库未附独立的 `LICENSE` 文件，默认保留权利。AIHub 计划中提出的“Core 代码 Apache-2.0、文档与示例 CC BY 4.0”是产品治理规划，不等同于对本仓库当前内容的授权；转载、再分发或商业使用前请先取得维护者明确许可，未来如添加 LICENSE 以仓库根目录文件为准。

## 与 infra / web 发布源的关系

本仓是从上游发布源拆出的独立公开快照与页面工程仓，**不是线上站点的部署仓**：

- 内容真源：三份 Markdown 位于 `ops/opensource-deploy/ai-content/`；`gen_ai_pages.py` 从这些源生成三张 AI 页。
- 线上发布：线上站点的公开页面仍由 infra 的 opensource 发布线按其发布系统生成/发布；本仓不包含该发布线的部署工具、主机/路由配置、站点存储、凭据或内部证据。
- web 镜像：web 仓只登记并镜像已发布页面，是派生镜像而非内容源；镜像可能带发布器注入的站内信息，不得从镜像拷回本仓，也不得用镜像替代 Markdown 源。
- 发布元数据：`*-module/module.json` 与 `projects/*.json` 是给上游发布系统读取的页面归属和 registry 契约；本仓不执行发布动作。内容发布流程是：修改 Markdown → `--selftest` + `--check`（必要时 `--write`）→ 同步上游发布源并按其流程发布 → web 镜像同步。
- 一致性口径：本仓初始内容与生成器来自上游 2026-12-04 版本；AIHub 第 4、7 章于 2026-12-05 按公开竞品调研资料集成更新，并把跨模型×harness 的资源禀赋感知子任务调度方案纳入参考架构。规范页由 Markdown + 本仓生成器产生，web 镜像去除发布器注入内容后应与规范页一致；本仓生成器保留更严格的 docs.ai4everyone.top 公开路径校验，与上游差异属于有意分工。不一致时以 Markdown 规范页和上游发布线的回读校验为准，不从镜像反推或手改生成 HTML。

## 双远端同步

维护用克隆约定有两个远端：`origin` 指向 GitLab 主库，`github` 指向 GitHub 镜像从库（只接受从主库发出的单向同步，不直接接受反向修改）。从 GitHub 克隆的副本只用于阅读或提交补丁；维护者需要把主库地址配置为远端，不能把 GitHub 镜像当作主库。同步是**单向、非强制、仅 main**：GitLab 已落库的提交按顺序 fast-forward 到 GitHub；不从 GitHub 拉取或合并回主库，不改写任一远端历史；默认不同步 tags/releases，当前也没有自动镜像任务，每次都由维护者执行下列流程。远端为公开仓库，只有通过生成器校验且可公开的内容才能推送。

```bash
# 一次性配置从库远端；URL 中不得包含用户名、口令或 token
git remote add github <GITHUB_REMOTE_URL>

# 每次同步前：先让内容与生成物通过校验，并确认工作区干净
python3 -B ops/opensource-deploy/gen_ai_pages.py --selftest
python3 -B ops/opensource-deploy/gen_ai_pages.py --check
test -z "$(git status --porcelain)"
git switch main
git fetch origin --prune
git merge-base --is-ancestor origin/main HEAD

# 先主库，再从库；显式单分支 refspec，不加 force
git push origin refs/heads/main:refs/heads/main
test "$(git ls-remote origin refs/heads/main | awk '{print $1}')" = "$(git rev-parse HEAD)"
git push github refs/heads/main:refs/heads/main

# 读回：两个远端 main 必须等于本地 HEAD
LOCAL=$(git rev-parse HEAD)
test "$(git ls-remote origin refs/heads/main | awk '{print $1}')" = "$LOCAL"
test "$(git ls-remote github refs/heads/main | awk '{print $1}')" = "$LOCAL"
```

- 凭据：使用 SSH key、凭据管理器或 `GIT_ASKPASS` 从受保护的机密来源读取；不得把 token 写入 URL、命令行参数、环境变量、仓库、`.git/config`、日志、报告或证据。使用 askpass 时用 `git -c credential.helper= ...` 避免继承的明文凭据存储；不要开启 `GIT_TRACE`/`GIT_CURL_VERBOSE` 等会打印请求头的跟踪。
- 失败处理：401/403、权限拒绝、网络失败、交互式提示、non-fast-forward 或远端 SHA 不一致时立即停止并报告；不重试改写、不改 URL/代理/出口、不用 `--force`、`--force-with-lease`、`+refspec`、`--mirror`、`--all` 或 `--tags`。需要整合时从主库 fetch 后正常合并/回滚重来。
- 主库 main 可能受保护；无直接推送权限时走合并请求，不绕过保护规则。GitHub 侧不接受直接编辑后反向同步，变更只在主库完成。

四档运行时基准（2026-12-19）：以 DSH 单臂顺序运行时间命名 3m/10m/30m/100m；3m=8 题实测 2.49min，10m=24 题 fast 子集校准约 9.63min，30m=64 题 fast 实测 28.09min，100m=88 题（fast64+hard24）分量估算约 94.2min（总预算 100min，未端到端实跑）；数据根 3m/10m/30m 复用 30min 数据根，100m 新数据根 `/hf3fs-jd/data/tmp/aihub-benchmark-100m-v1/`；旧 smoke/fast 别名保留，旧 hard 不再为顶层 tier，其 24 题并入 100m。

OpenWorker 对比（2026-12-19）：A 单 Agent 对单 Agent，3m 档 DSH 8/8 149.469s vs OpenWorker 8/8 130.454s；30m 档 DSH 63/64 1685.517s vs OpenWorker 63/64 1193.255s（OpenWorker 更快，质量均值同为 4.995/5）；B OpenWorker 原生 Agent Teams 在 3m 4 题子集 4/4 Q5，合计 626.091s，明显慢于单 Agent；报告 ops/aihub-benchmark/OPENWORKER_COMPARISON.md，数据在 3FS openworker-comparison-report.md/.json。

首页重组为五部分（2026-12-19）：AIHub 首页改为 产品定位 / 竞品分析 / 测评标准 / 测评结果 / 发展规划 五个子页；测评结果页记录 DSH vs OpenWorker A/B、六臂并行及其他五款 harness 对照；OpenWorker A 与 DSH 通过率与质量相同，仅总耗时描述性更快，单次运行不构成显著优于。

AIHub 页面变更记录（2026-12-19）：全部 126 个 AIHub 页面增加《本页变更记录》与页脚页面版本标识；变更真源为 ops/opensource-deploy/aihub-page-changelog.json，生成器 gen_ai_pages.py 统一注入；网页显示版本/日期/原因表，打印时紧凑显示且 4 个临界页隐藏变更块以保持 ≤2 A4。

公平重测（2026-12-19）：30m 档 64 题、七臂并行同 4 worker/臂、同模型/超时/verifier/日期；总墙钟 716.28s；pi 总时间 141.508s 最快，OpenWorker 245.410s，dsh 381.937s，codex 713.803s；OpenWorker 与 pi/claude-code/dsh/codex/antigravity 均 64/64 Q5.0，opencode 63/64。OpenWorker 速度显著快于 DSH（任务级配对 p=0.0001，总时间低 35.7%）但质量持平，非全面显著优于；详细见测评结果页。

排名稳定性研究（2026-12-19）：按标准对 3m/10m/30m 各重复 k=3，七臂同 4 worker/臂；3m 重复间 Spearman 0.143/0.179/0.964 不稳定；10m 0.893/0.929/0.750、30m 0.857/0.893/0.964 粗分组稳定（OpenWorker 在 10m/30m 三次均总时间第 5，pi 30m 三次第 1）；但精确排名与质量门不稳（30m 仅 claude-code 三次均 64/64 Q5，OpenWorker 64/62/61）。3m 仅冒烟，10m/30m 可粗分组，精确名次不可靠；详情见结果页《单 Agent》章与 3FS stability-study-20261219.md/.json。

竞品分析首页重排（2026-12-19）：按知名度与效果列出 Top 10 竞品并附简要分析（Microsoft、Google、Claude Code、Codex CLI、GitHub Copilot、OpenHands、OpenWorker、Dify、LiteLLM、Orca）；其余竞品与详细子页折叠；页面 1 页 A4。

harness-of-harnesses MVP（2026-12-19）：新增 aihub/technical/index.html《技术方案》并在首页作为六个部分之一；roadmap 重写为分阶段工作计划。MVP ops/aihub-benchmark/harness_mesh_mvp.py 在 3m 档 8 个独立任务上：DSH 单 session 基线（允许 8 subagents）247.92s vs 主控 + 8 个 DSH 子 harness 88.146s（2.81×），双方 8/8 Q5.0，额外 setup+verify 开销 +0.164s；差距包括 8 题=子代理上限、k=1、无 LLM 拆解/冲突/预算/重试、仅 DSH child adapter；报告 ops/aihub-benchmark/MESH_MVP.md 与 3FS mesh-mvp-report-20261219.md/.json；AIHub 127 页，module 2026-12-21。

LLM 拆解器/监督器 MVP（2026-12-19）：新增 ops/aihub-benchmark/harness_mesh_llm.py（LLM planner + LLM supervisor + DSH child sessions + 独立 verifier）；3m 8 独立任务上 DSH 单 session 基线 247.92s vs LLM 主控 186.896s（1.33×，dispatch 1.40×），双方 8/8 Q5.0；planner 9.479s、supervisor 合计 7.072s；监督器对 gradebook 首次 120s 超时决定 retry，第二次成功；确定性清单 ablation 88.146s（2.81×）。剩余差距：监督仍是完成后审查、无法阻止首次超时；8 题=子代理上限、k=1、无 >8/混合 harness/DAG/预算/重试（仅一次）/配额/证据重放；报告 ops/aihub-benchmark/MESH_MVP.md 与 3FS mesh-mvp-report-20261219.md/.json；技术方案与 roadmap 已更新。

变更记录版本链接（2026-12-19）：AIHub 全部 127 页的《本页变更记录》每个版本号增加指向对应 GitLab commit 的超链接（283 个版本记录映射到 23 个提交）；注册表 ops/opensource-deploy/aihub-page-changelog.json 每条记录含 commit；生成器 gen_ai_pages.py 校验 SHA 并渲染版本链接；module 2026-12-21。

全量测试子页（2026-12-19）：测评标准下新增 aihub/standards/full-tests/index.html《全量测试》，按知名度排序 Top 10 benchmark 题库（MMLU/MMLU-Pro、HumanEval/HumanEval+、SWE-bench/SWE-bench Verified、GAIA、GPQA、AIME、OSWorld、WebArena、Terminal-Bench、τ²-bench）并逐项简要分析；给出聚类维度与测试映射；其余题库折叠；明确外部题库尚未在 AIHub 全量运行；AIHub 128 页；module 2026-12-21。

全量测试资产镜像（2026-12-19）：Top 10 benchmark 代码快照已推送 GitLab mch/aihub-vendor（commit 82479fef5957c82519cee8d13f209ff528781f7d，benchmarks/：mmlu-code、humaneval、humanevalplus、swe-bench-code、gpqa、osworld、terminal-bench、tau2-bench、webarena）；数据在 3FS /hf3fs-jd/data/tmp/aihub-benchmarks-full-20261219/data/ 与 assets-manifest.json；全量测试页新增 3FS/GitLab 路径与状态（MMLU canonical、Verified、AIME/HumanEval 数据；GAIA/GPQA gated/加密；OSWorld/WebArena 配置；Terminal-Bench 代码+元数据；tau2 部分数据）。module 2026-12-21。

折叠题库 best-effort 镜像（2026-12-19）：GitLab aihub-vendor commit 3c805c4 新增 BrowserGym、Aider Polyglot、DS-1000、MLE-bench、WorkArena 代码快照；3FS data/folded 新增 GSM8K、MATH-500、MBPP 数据；AgentBench、MiniWoB++、LiveCodeBench、Arena-Hard、Spider 克隆超时、其他折叠项未镜像；全量测试页已标注路径与缺口。module 2026-12-21。

竞品分析双专栏与 skills 镜像（2026-12-20）：competitive/index.html 现含《Harness》《Skill》两个专栏；GitHub 高星 harness 效率 skills 仓库镜像到 GitLab mch/aihub-vendor:skills/（commit 2d76b0f，11 个仓库，skills/skills-manifest.json）；全量测试页更新 GPQA repo 解压、WebArena env/media、BFCL(51 文件)、SWE-bench Pro(5 文件)、BigBench、LiveCodeBench/RepoBench/CodeContests 部分 README 等；未完成项仍含 GAIA gated、OSWorld/Terminal-Bench/tau2 大体积环境资产、以及部分超时/大体积折叠题库与 ECC/Graphify skills。module 2026-12-21。

数据共享与 skills 测试（2026-12-20）：共享数据迁移到 3FS `/hf3fs-jd/shared/aihub/`（root:root 555；数据 555/444，所有用户可读不可写；旧 /hf3fs-jd/data/tmp 路径为兼容 symlink；README/MANIFEST/SHA256SUMS 已发布）。新增 AIHub《数据共享》子页与《Skills 系统化测试》子页（静态评估 + 12-round DSH pilot，12/12 Q5）。AIHub 132 页，module 2026-12-21。

aihub-* 统一迁入共享目录（2026-12-20.1）：competitive-research/competitor-sync/dsh-baseline/p0-adapters/p1/page-integration/repo-sync/research/a4-browser 已迁入 /hf3fs-jd/shared/aihub/ 并 chmod 只读；旧 tmp 路径为兼容 symlink；唯一例外 aihub-private-quarantine-20261220 保留私有。module 2026-12-21。

标准 10m benchmark（2026-12-20.2）：两层架构 LLM mesh 与 SOTA pi 同协议 k=3（24 题、120s/题、600s cap、4 worker、prompt 原样保留）均 72/72 通过 Q5；pi 均 55.32s vs mesh 均 175.19s（mesh 3.17× 更慢、无质量优势）；新增《两层架构标准 10m 实测》页；证据在 /hf3fs-jd/shared/aihub/aihub-mesh-10m-20261220/。

标准 30m benchmark（2026-12-21）：两层架构 LLM mesh（pi child）与 SOTA pi 同协议 k=3（64 题、120s/题、1800s cap、4 worker、prompt 原样保留）：pi 均 165.76s、192/192 Q5；mesh 均 293.25s、190/192 Q4.9965（log-summary 隐藏测试重试未修复）；mesh 慢 1.77×、无质量优势；新增《两层架构标准 30m 实测》页并分析 mesh 适用条件；证据在 /hf3fs-jd/shared/aihub/aihub-mesh-30m-20261221/。

GitHub skills 全量归档（2026-12-21.1）：补齐 ECC、Graphify、sickn33、hallmark、scientific-agent-skills、archify、marketingskills 7 个仓库；AIHub 跟踪的 18 个 skills 仓库全部镜像到 GitLab mch/aihub-vendor:skills/（commit dd2c206），合计 14,805 个 SKILL.md；清单/SKILLS/SHA256、共享 aihub-skills-full-20261221/ 元数据、竞争分析与数据共享页已更新。

高星 harness 源码归档（2026-12-21.2）：补入 pi、Aider、Roo Code、Continue、Hermes Agent、AutoGPT、Langflow、Browser Use、Semantic Kernel、smolagents、PydanticAI、Agno、Open Interpreter、MetaGPT、LlamaIndex、Haystack、Camel、learn-claude-code、claw-code 共 19 个高星框架；累计 78 个 scoped harness/agent 框架源码快照；归档在 GitLab mch/aihub-vendor:sources/ commit a897d5a，SOURCES.sha256 全量校验通过；SOURCES.md/README/共享元数据/竞争分析与数据共享页已更新。

交付效率扩展（2026-12-21.3）：新增 24 个高星工具/UI/应用/技能源码快照（agency-agents、gstack、open-webui、firecrawl、spec-kit、cc-switch、claude-mem、open-design、impeccable、taste-skill 等），OpenWorker 本地源码统一归档到 GitLab mch/aihub-vendor:sources/（commit 181f44a）；累计 103 个 scoped sources；SOURCES.sha256 全量校验通过；共享元数据/竞争分析与数据共享页已更新。n8n（下载过慢）与 openclaw（23.6GB）仍为例外。

明确单 Agent SOTA 基线（2026-12-21.4）：测评结果页定义速度/总时间主 SOTA 基线为 pi（10m 57.1s、30m 157.4s，均第 1），质量门 SOTA 基线为 claude-code（30m 唯一 3/3 64/64 Q5，均 181.5s）；opencode/dsh/codex/antigravity/OpenWorker 为参照臂；两层架构主基线对比沿用 pi。

SOTA 复现方法（2026-12-21.5）：测评结果页 SOTA 方案补充复现简述（共享只读数据复制到可写目录、MODELHUB_API_KEY、七臂并行/k=3/10m/30m 命令、summary/results 与质量门判据）；Benchmark 页更新完整复现步骤（含 OpenWorker/loopback、BIN 路径和新环境注意事项）。

30m 排名排序（2026-12-21.6）：测评结果页单 Agent SOTA 对照表按 30m 排名升序（pi、antigravity、claude-code、opencode、OpenWorker、dsh、codex），明确排名为 3 次重复总时间名次均值。

质量门优先口径（2026-12-21.7）：只有同档 3 次重复全部通过质量门的臂才比较耗时；10m SOTA 基线 pi（6 臂 3/3 通过），30m SOTA 基线 claude-code（唯一 3/3 64/64 Q5，181.5s）；30m 其余 6 臂不参与跨臂耗时排名；撤回 30m mesh 与 pi 的 1.77× 对比（mesh 190/192 未过 3/3）；10m mesh 双方 3/3 通过，3.17× 对比有效。

公平重测与标准（2026-12-22）：测评标准页明确正确性优先、3/3 质量门硬门槛、300s 安全超时、只在通过臂间按配对耗时排名；七臂 10m/30m×k=3 重测完成（10m 7/7 通过 3/3，pi 最快；30m pi/dsh/codex 通过 3/3，pi 最快；6 run 超时数 0）；旧 120s 结果保留历史；证据 /hf3fs-jd/shared/aihub/aihub-fair300-20261221/ 与 ops/aihub-fair300/。

 k=5 正式公平重测（2026-12-22.1）：补齐 k=5（10m/30m 七臂，300s 安全上限，共 10 run、3,080 episode，超时均 0）；正式质量门 5/5；10m 7/7 通过、30m pi/dsh/codex 通过，pi 为两档 SOTA 基线；结果页改为 challenger vs SOTA 一对一配对 W/T/L、几何平均耗时比+95% CI/显著性；100m 6000s 作为已接受超长例外；证据 aihub-fair300-20261221/。

质量门未过方案纳入评估（2026-12-22.2）：所有 7 臂均报告正确交付率（Wilson CI）、质量包容交付对比（双方通过比耗时、单方通过则通过者胜、失败计 SOTA 胜、不伪造耗时/不设任意罚分）、双方通过条件耗时比；SOTA 声明要求 5/5 且交付/条件耗时显著领先；30m claude-code 4/5、antigravity/OpenWorker/opencode 3/5 均纳入评估，做对时仍慢 1.29–1.96×，未改变 pi SOTA；标准/结果/report/delivery_metrics 已更新。

 Wilson 可靠性门槛替代 5/5（2026-12-22.3）：取消零容忍 5/5 全通过门，改为正确交付率 Wilson 95% CI 下界≥95%；所有 7 臂纳入（30m 最低下界 96.83%）；失败仍计入交付对比（失败算 SOTA 胜、不伪造耗时）；条件耗时比限双方通过样本；pi 保持 10m/30m SOTA；标准/结果/report/delivery_metrics 已更新。

结果页 30m 表按条件耗时比排序（2026-12-22.4）：7 臂按《条件耗时比（95% CI）》升序：pi、claude-code、opencode、antigravity、OpenWorker、dsh、codex。

结果页新增 Harness 版本号（2026-12-22.5）：10m/30m 全部 10 个 run 一致记录 pi 1.6.0、claude-code 2.1.330 (Claude Code)、opencode v2.5.1、antigravity 1.6.0、OpenWorker owteams-cli 0.1.0-beta.10、dsh 0.3.0-rc.4、codex codex-cli 0.179.0。

 30m 五题库 k=5 正式评估（2026-12-23）：A–E 各 64 题（B–E 由 8 个 pi worker 按 category 独立生成，5/5 banks validator 64/64）；25 run、11,200 episodes；固定 28 并发（70 并发 RPM 429 pilot 作废）；7 臂聚合 Wilson 下界>96%；pi 为聚合交付/可靠性基线；per-bank 条件排名 pi 在 A/D/E、opencode 在 B/C 第一；domain 反转（config-migration/data-processing/migration 等）；Bank C/D 可靠性更低；无跨全部 bank/domain 稳定 SOTA；报告与证据在 ops/aihub-multibank/ 与共享 aihub-multibank-30m-20261222/、aihub-30m-banks-20261222.tar.gz。

 full-tests Top 30 与第五档 full（2026-12-23.1）：full-tests 页扩展为 Top 30 外部 benchmark 并展示题量合计（Top10 29,589、Top11–30 71,729、Top30 101,318，单位含题/任务/实例，版本口径明确）；标准页新增第五档 full（按 benchmark 分桶、固定版本/官方协议，不参与自建 3m–100m SOTA 排名）；100m 6000s 例外保留。

 项目级整档交付基准（2026-12-23.2）：正式口径改为项目级整档交付——每个（harness×档位/题库×repeat）一个完整项目交付环境，不按单题拆容器/沙箱/cgroup/逐题 timeout，关注完整性 completeness 与整体交付耗时 makespan，3m cap 180s、10m cap 600s，交付后由独立 verifier 逐题校验产物快照；runner 为 ops/aihub-benchmark/run_project.py，3m/10m 数据与结果在 /hf3fs-jd/data/tmp/aihub-project-20261223/（含 comparison.json）。3m（8 题/k=5/7 臂）：opencode、claude-code、openworker 5/5 完整交付；pi、antigravity 4/5（各 1 次 log-summary 失败）；codex 3/5（2 次 180s 触顶超时）；dsh 1/5（4 次 180s 触顶超时），所有臂 quality≈5.0；完整交付中位耗时 opencode 33.270s、claude-code 40.449s、openworker 65.608s 领先。10m（24 题/k=5/7 臂，5 个 repeat summary 全部出现）：opencode、pi、openworker、claude-code、antigravity 均 5/5 完整交付；codex 4/5（1 次 1 题失败，completeness 0.9583）；dsh 1/5（4 次 600s 触顶超时）；全部臂 quality≈5.0；完整交付中位耗时 opencode 157.413s（均 164.976s）最快，pi 253.741s（均 227.585s），openworker 322.591s，claude-code 333.043s，antigravity 343.083s，codex 396.361s，dsh 489.349s（仅 1 次完整）。30m 五题库 k=5 逐题结果仅作历史/旧协议，不作为项目级正式结论；full-tests Top 30 合计 101,318 与第五档 full（外部协议独立、不与自建档混算）保留。

 2026-12-23.3 审计修复：10m antigravity r2 首次 rc=-7 已整次重跑为 rc=0/213.433s；complete 判定要求 returncode==0；标准/结果/benchmark 明确同机进程级隔离与无硬配额限制；comparison 统一为最终 analyze_project.py schema；披露 3m log-summary hidden 规范歧义与 3m/10m 题集重叠；旧 30m 逐题结果仅历史，30m 项目级重跑待做。

 2026-12-23.4 主指标调整：结果主表改为“整体交付耗时”（每个项目交付 run 的 wall-clock；k=5 全部 run 纳入；超时按 cap 右删失标 *；5次均值+明细），与完整/5、completeness 并列；complete-only makespan 仅辅助；3m/10m opencode 整体交付耗时均值最低（33.44s/164.98s）且 5/5；standards/results/benchmark/report/comparison/共享证据同步。

2026-12-23.5 正交 model×harness 与 30m 正式主档：五档 3m/10m/30m/100m/full 中正式主档为 30m（bank-A 64 题=单项目，约 30 分钟题量，k=5，cap 1800s，项目级整体交付耗时+完整性，独立 verifier），按正交 model×harness 测评。Harness 轴固定 `modelhub/deepseek-flash` 已完成 5 次重复（35 run、2,240 task_results）：整体交付耗时均值最低 opencode 518.02s 但完整 3/5（completeness 0.991），pi 850.58s、antigravity 916.43s、claude-code 940.63s、codex 1021.65s 均完整 4/5（0.997），dsh 1446.75s* 3/5（r4 触顶 1800s cap 右删失、快照 64/64 属 deadline-full-timeout，全内容 4/5），openworker 5/5 在 6–7s 以 rc=1 退出为 proxy `model_not_found` 基础设施失败（单列 0/5、不进入能力排名、不当作能力失败、未静默重试）。Model 轴固定 dsh 0.3.0-rc.4，待按同 30m 标准统一重跑；3m/10m 为小档诊断；旧 30m 五题库逐题与 harness.html v035/model-compare v006 仅历史参考、不混算；100m 6000s 为已接受超长例外；full=full-tests Top 30 合计 101,318（31 条），新增 Domain 聚类页（7 domain：软件工程 42.20% 加权/10 项、知识与 STEM 27.78%/6 项、Agentic 22.06%/7 项；Top5 集中度 82,875=81.80%，Top3 加权 92.04%/等权 74.19%）。

 2026-12-23.6：openworker 30m 根因修正为 80KB prompt 被 harness 拒绝（非 API 故障），PROJECT_TASKS.md 回退修复后 k=5 均值 415.16s/2/5/0.975/0 超时；新增 Soft Skills 实验页与 10m A/B（A -3.8% 噪声大、B held-out k=1）；共享 aihub-openworker-30m-20261223、aihub-skills-20261223；页面/证据同步。

 2026-12-23.7：结果页移除 Harness 轴《完整/5》列；completeness 均值明确为全部 k=5 次 run 的题级 pooled 通过率 Σpassed/Σplanned（不过滤失败/超时、每题等权、超时快照计入并单列、infra 单列、同题库同分母才可比）；standards/benchmark/evaluation/harness/analyzer 同步。

 2026-12-23.8：测评结果整合为唯一入口，分《模型》《Harness》《Skills》三个正交部分；移除独立 evaluation 页面并更新全站链接；结果表移除完整/5 列，completeness 均值=pooled Σpassed/Σplanned；metadata/index/standards/benchmark/data-sharing/changelog 同步。

 2026-12-23.9：结果页《1. 模型》按用户要求改为固定 harness opencode 重测，30m bank-A 64题/k=5/1800s，4 模型（GPT-6.2-Sol 329.50s/1.0000、Flash 354.86s/0.9969、V4-Flash 380.28s/0.9938、GPT-6.3-Astra 387.61s/1.0000），与 Harness 同表格式；GPT 两次 provider 瞬态错误整次重跑已披露；共享 aihub-model-opencode-20261223；standards/benchmark/data-sharing/roadmap/index 同步。
