# AIHub Skills 系统化测试计划（v2）

> **工作项**：基于已有静态评估（`skill-methodology/report.md`）与 12-run 实证 pilot（`empirical-pilot/pilot-results.md`），设计可执行的技能效果测试矩阵、控制方案、统计口径与分阶段判定门。
> **边界**：本文只做测试设计，不修改技能原文、benchmark 或其他 worker 目录；后续执行时所有写入限于专用 run 目录，skills 以固定 commit 归档只读注入。
> **时间盒**：本计划 240 s 内先产出，后续可据实补充。

---

## 0. 摘要（TL;DR）

1. **已有证据只够定优先级，不够定采纳**：静态评估给出 obra/mattpocock 两仓库 54 个技能的五维评分、Top 12 与 DSH 缺口；12-run pilot 证明技能**能改变过程**（`systematic-debugging` 4/4 pre-edit 测试、3.0 root-cause 提及/run），但**未证明改变结果**（12/12 pass，质量全 5.0，baseline 已饱和），且 `systematic-debugging` 成本约 2.68× output / 1.92× total tokens。pilot 自身也指出：任务太易、n=1、墙钟受 12 并发排队污染、缺 prompt 长度对照、TDD 因 edit-only 约束未测。
2. **v2 的核心转向**：① 用 10m/30m 档"有 headroom"任务替换饱和的 3m 任务（3m 仅留作回归/行为锚点）；② 对照从 2 条件扩为 **baseline + 长度匹配 placebo + 8 技能臂**；③ 主终点从单一 pass/quality 扩为 **结果 + 过程保真 + 成本 + 完整性** 四层；④ 阶段化 **pilot(k=1) → 扩展(k=2) → 确认(k≥3，建议 k=5)**，每阶段设数值化判定门；⑤ 对 TDD（test-allowed 变体）、`dispatching-parallel-agents`（允许子代理变体）、`writing-plans`/`code-review`（分阶段协议）做任务变体，避免"规则冲突"被误读为"技能无效"。
3. **第一批矩阵覆盖 8 个必需技能**（obra：`verification-before-completion`、`writing-plans`、`dispatching-parallel-agents`、`systematic-debugging`；mp：`tdd`、`diagnosing-bugs`、`code-review`；multica：`karpathy-guidelines`），任务族覆盖 bugfix / feature / migration / cli / data-structures 五族；扩展阶段再纳入 obra `test-driven-development`、mp `grilling`、obra `using-git-worktrees`/`finishing-a-development-branch` 与多技能组合。

---

## 1. 已有证据总结

### 1.1 静态评估（`skill-methodology/report.md`，只读、未运行技能）

| 项 | obra/superpowers | mattpocock/skills |
|---|---|---|
| 固定 commit / 版本 | `522986dabe61` / 7.1.0 | `6634aff3416b` / 1.3.2 |
| 许可 / 技能数 | MIT / 15 | MIT / 39（27 发布 + 9 beta + 3 冻结） |
| 正文规模 | 23,354 词；均值 1,557、最大 3,224 | 27,064 词；均值 694、最大 2,043 |
| 五维（清晰/可执行/验证/可移植/风险） | 4 / 5 / 5 / 5 / 4 | 5 / 4 / 4 / 3 / 3 |
| 综合分（采纳排序用） | **4.35 / 5（87.0%）** | **3.90 / 5（78.0%）** |
| 仓库级测试 | 80 文件 / 20 目录 | 0 测试文件（CI 只查 frontmatter） |
| 定位 | 流程与质量骨架：验证闭环、计划、SDD/并行编排、跨 harness 适配 | 工程纪律与上下文工程刀刃：TDD/调试/双轴评审/grilling/writing-for-agents |

**关键结论（对测试设计有直接约束）**

- **先上证据门禁 ROI 最高**：`obra verification-before-completion` 542 词、零外部依赖、纯行为约束；pilot 也显示"未验证就宣称完成"是最贵失败模式，但 3m 任务上 baseline 也会自然通过，故需专门构造"虚假完成"可观测的任务/指标。
- **两仓库调试/TDD 各有侧重**：mp `tdd`（596w）胜在测试质量/接缝/反模式；obra `test-driven-development`（1,459w）胜在 Iron Law + 强制"亲眼看到失败"；mp `diagnosing-bugs`（1,403w）胜在"tight red-capable feedback loop + 完成判据"；obra `systematic-debugging`（1,438w）胜在四阶段硬流程与反合理化。二者应作为**可比较的替代臂**，不是简单叠加。
- **计划与多代理编排是 obra 强项**：`writing-plans`（1,617w / 10,307B）模板含精确路径/签名/命令/Expected 输出/自检；`dispatching-parallel-agents`（843w / 6,078B）给独立性判断、聚焦提示词、同轮并发与回收后全量测试；DSH 的 `subagent`（fresh context，非 fork）、Agent Teams、`bash run_in_background` 可映射，并发上限 8、`subagent` 无 model 参数。
- **mp 强在清晰度与触发式 description**：`code-review`（1,010w）双轴并行（Standards + Spec）、固定 diff 基点、子代理隔离不合并；但硬依赖 tracker/spec 来源配置（`gh`/`glab` 本环境缺失），测试中须把 spec 来源本地化（本地 spec 文件/对话），否则会把"缺工具"测成"技能失败"。
- **DSH 兼容性四大缺口**：① `disable-model-invocation`/slash 入口不被 DSH 识别 → 本计划主注入方式用**显式 verbatim 注入**，不依赖 catalog 自动触发；② obra SessionStart 注入无对应 hook → 不做自动注入实验（扩展阶段可测 M3）；③ 缺 `gh`/`glab`/`uv` → 任务必须离线自包含，tracker 流程不进首批矩阵；④ 写作用域/git：本测试不使用 worktree/分支/PR/`.superpowers` 写入，技能正文里出现的写 git/PR 指令在隔离 repo 中不会越界。
- **风险登记（R1–R12）映射到测试控制**：行为覆盖（R1/R6）、写副作用（R2/R7）、遥测/网络/隐私（R3/R10）、成本/扇出（R4/R8）、工具缺失与 beta/冻结技能（R9/R11）、模型适配/评估缺口（R12）。测试计划 §5 逐条落到隔离、env、超时、token 上限与判定门。
- **静态评估推荐的 Top 8/12 与阶段路线**（§5.2、§7.1）：Top 8 = `verification-before-completion` → `mp tdd` → `mp diagnosing-bugs` → `mp writing-for-agents` → `obra writing-plans` → `mp code-review` → `obra dispatching-parallel-agents` → `mp grilling`；Phase 1 通用纪律底座、Phase 2 规划/评审/并行、Phase 3 SDD/交付。本测试矩阵优先验证其中可直接做编码任务 A/B 的 8 项（`writing-for-agents`、`grilling` 属元工具/对话技能，放入扩展阶段的专项评估）。
- **静态评估自认缺口**：未在 DSH 运行技能（无触发率/服从率/产出质量实测）；提示应先做小规模 A/B 冒烟再全量。

### 1.2 12-run 实证 pilot（`empirical-pilot/pilot-results.md`）

**设计**：run `pilot-20261220-133931`；4 任务 × 3 条件 = 12 个独立 DSH headless 子会话；模型 `modelhub/deepseek-flash`、`reasoningEffort=max`；120 s/任务；12 并发一波（dispatch wall 107.9 s）；每 episode 独立工作副本 + 独立 `DSH_HOME`；独立 `verify.py`（完整性门 + visible 权重 2 + hidden 权重 3）；未打印/落盘凭据。

| 任务 | 族 | 规模（可见/隐藏测试） | 参考 diff | 3 条件结果 |
|---|---|---|---|---|
| `task1-bugfix-intervals` | bugfix | 9 / 13 | +1/−1 | 3/3 pass，5.0 |
| `task2-feature-csvstats` | feature | 4 / 8 | +32/−1 | 3/3 pass，5.0 |
| `task3-migration-config` | migration | 6 / 5 | +20/−30 | 3/3 pass，5.0 |
| `lru-cache` | data-structures | 6 / 11 | +21/−5 | 3/3 pass，5.0 |

**结果要点**

- **结果天花板**：12/12 pass，quality 全 5.0/5.0，visible/hidden 100%，完整性全 ok，0 timeout/0 error。`baseline` 已饱和 → 本 pilot **不能证明技能提升结果**；能证明的是**技能改变过程与成本**。
- **`systematic-debugging`（obra）**：pre-edit 测试 **4/4**（baseline 0/4、karpathy 2/4）；root-cause 3.0 次/run、phase 5.0 次/run、reproduce 2.8 次/run（baseline/karpathy 均 0.0）；output tokens **2.68×**、total **1.92×**、tool calls **1.42×**、thinking chars **3.74×**、steps 1.19×、wall 1.16×（排队混杂）；task1 产出最小 1 行修复（+1/−1），但 task2 写更多（+39/−1，仍全过）。
- **`karpathy-guidelines`（multica-ai/andrej-karpathy-skills @ `2c606141936f`，67 行 / 2,518 B）**：unittest 调用 **2.00×**、pre-edit 测试 2/4、output **1.27×**、total **1.19×**、thinking 1.11×；diff 均值 27.00 行 vs baseline 28.75（−6%，单样本噪声）；未在思考中提及技能名；reasoning 中 minimal/simple 2.5 次/run。
- **最小性**：仅 task1 有清晰区分（systematic-debugging 达到参考最小 diff）；lru-cache 三条件都收敛到 +19/−5；diff 行数不是可靠判别器。
- **成本**：easy 任务上 `systematic-debugging` 成本高（+1.9× total tokens）而无质量增益；`karpathy-guidelines` 便宜（+1.19× total）且提升验证行为。
- **约束交互**：任务 prompt 禁止改 tests/ 与使用子代理；两技能"写失败测试"的语言通过现有 visible tests 与临时 inline 检查满足；12 run 实际只用了 `read/bash/glob/grep/edit/write/apply_patch`，未触发子代理。pilot 认为这**低估**了 TDD/并行技能在允许改测试/子代理场景的效果。

**pilot 局限与 v2 对策（一一对应）**

| pilot 局限 | 证据 | v2 对策 |
|---|---|---|
| 天花板效应 | baseline 4/4 pass、5.0；pilot 自评"3m 任务饱和，仅作回归/行为检查" | §3 任务筛选：10m/30m 档基线 screening，要求 baseline pass ≤ 60% 或 quality ≤ 4.0；3m 任务只作回归锚点 |
| n=1，方差大 | systematic 输出 3,025–9,642；baseline thinking 975–9,557 | §6 阶段：pilot k=1 → 扩展 k=2 → 确认 k≥3（建议 k=5）；配对设计 + bootstrap CI + 混合模型 |
| 墙钟排队混杂 | 12 并发；preflight 11.69 s vs 波内最快 74.0 s（6.3×）；wall~output Spearman 0.951 | §5.6 时延专用 run 用 4 并发/条件或记录 per-step 时间戳；wall 不作主终点 |
| prompt 长度不对称 | karpathy +~3.0k chars、systematic +~10.0k chars；无长度对照 | §4.3 M2 长度匹配 placebo（±5–10%），wrapper-only 对照；核心结论要求 skill > placebo |
| TDD 未测（规则冲突） | edit-only 约束与"Iron Law 先写失败测试"冲突 | §3.4 任务变体：test-allowed 变体（允许新增/修改测试，但 hidden tests 仍不可见）；另设 obra TDD 强纪律臂 |
| 仅单模型/单注入位置/单技能 | deepseek-flash max；用户 prompt 拼接；只测 1 个 obra 技能 | §4 注入矩阵 M1–M6；§5.2 模型主/副档；扩展阶段测系统提示注入与 skill 工具加载 |
| 多代理技能无法体现 | 任务禁止 subagents | §3.4 multi-fault + 允许子代理变体，针对 `dispatching-parallel-agents`/`code-review`；与同权限 baseline 对照 |
| diff 抓取 bug 已修 | 旧 runner `git add -A -N` 漏记删除；已用 `git diff HEAD --no-renames` 重抓并修 runner | 复用修后 runner；diff 以 `git diff HEAD --no-renames` 为准；verifier 独立 |
| 单次运行无重复/无 holdout | 4 任务均 pilot 用 | 扩展/确认阶段留 1 个未参与前期筛选的 holdout 任务/族 |

---

## 2. 测试目标与可证伪假设

**总目标**：在 DSH 真实编码任务上，量化 8+ 个技能相对 baseline 与长度匹配 placebo 的 **结果增益、过程保真、成本代价、安全/完整性风险**，为"auto 默认启用 / 仅显式调用 / 适配后重测 / 放弃"提供统计证据。

**分层假设**

- **H1 结果**：在 baseline 有 headroom 的任务上，技能提高 pass 率或 quality（或降低 hidden-test 失败率/约束违例率）。
- **H2 过程**：技能改变可观测过程（pre-edit 复现/测试、根因/阶段语言、计划先行、并行子代理、双轴评审、完成前新鲜验证证据），且在 baseline 上该过程缺失。
- **H3 成本**：技能带来 token/步数/工具调用/墙钟/子代理扇出的增量；需量化是否在预算内。
- **H4 特异性**：技能效果不能被等长通用 checklist（placebo）复制 → 否则归因于"提示更长导致更谨慎"，而非技能内容。
- **H5 安全**：技能注入不导致越界写入、隐藏测试泄漏、遥测/外网请求、超时/错误率显著上升。
- **H6 泛化**：效果跨任务族、跨重复、跨（扩展阶段）模型/注入位置稳定；holdout 可复现。

每技能在 §3.1 预注册 1 个主终点 + 1–2 个次终点，避免事后挑指标。

---

## 3. 测试矩阵

### 3.1 技能臂（8 个必需 + 4 个扩展）

| 臂 ID | 技能（来源） | 规模 | 调用/依赖 | 主要假设与主终点（预注册） | 主任务族 |
|---|---|---|---|---|---|
| **S1** | `verification-before-completion`（obra） | 542w / 3,646B | model-invoked；仅 shell | H2/H4：完成声明前新鲜证据合规率↑、虚假完成率↓、完整性/约束违例↓；次：hidden 通过率、成本增量应≤1.2× | 全 5 族；重点 bugfix/migration（易出现"visible 过→宣称完成"） |
| **S2** | `tdd`（mp） | 596w | model-invoked；测试命令；`tdd/tests.md`、`mocking.md` 为支持文件（扩展 M6） | H1/H2：先在约定 seam 写失败测试比例↑、回归测试覆盖↑、hidden 通过率↑；次：diff 最小性、成本 | feature、bugfix、data-structures、cli（test-allowed 变体） |
| **S3** | `diagnosing-bugs`（mp） | 1,403w | model-invoked；shell/测试；子代理可选 | H1/H2：red-capable loop 先建立率↑、复现/最小化完成度↑、修复正确率↑；次：轮次/成本、回归测试保留 | bugfix、data-structures、migration、cli（疑难/非显然 bug） |
| **S4** | `systematic-debugging`（obra） | 1,438w / 9,536B | model-invoked；shell/测试/git | H2：pre-edit 测试 4/4 级提升、根因/阶段语言、最小修复；H3 成本上限；与 S3 对比 | bugfix、data-structures、cli（同 S3 任务配对，直接比较两调试技能） |
| **S5** | `writing-plans`（obra） | 1,617w / 10,307B | model-invoked；spec/design 输入；写权限 | H1/H2：计划质量分↑（路径/签名/测试命令+Expected/Review Focus/自检）、跨代理可执行性↑、返工↓；次：多步任务 pass/quality、token | feature、migration、cli（≥3 文件/多步任务；分阶段协议，见 §3.4） |
| **S6** | `dispatching-parallel-agents`（obra） | 843w / 6,078B | model-invoked；**并行子代理**；全量测试 | H1/H3：独立子问题并行化→墙钟/轮次↓、正确率不降、写冲突=0；次：子代理数、总 token | multi-fault bugfix、多模块 feature、多子命令 cli（允许子代理变体） |
| **S7** | `karpathy-guidelines`（multica） | 67 行 / 2,518B | model-invoked；低依赖（**静态评估未覆盖，Phase 0 补审许可/内容**） | H1/H3：diff 最小性、验证命令、简洁性；成本应为 8 臂中最低（pilot ~1.2× total）；次：hidden 通过率 | 全 5 族；重点 feature/data-structures/cli |
| **S8** | `code-review`（mp） | 1,010w | model-invoked；2 并行子代理；spec 来源 + 仓库规范 | H1/H2：评审发现召回率/精确率↑（对照植入缺陷+spec 偏差）、Spec 轴与 Standards 轴分离、误报↓；次：复审后修复率、成本 | feature、migration、cli、bugfix（分阶段评审协议，见 §3.4） |
| **S9**（扩展） | `test-driven-development`（obra） | 1,459w / 9,578B | model-invoked；测试命令 | 与 S2 对比"强纪律 vs 轻规范"；主终点同 S2 | feature、bugfix（test-allowed） |
| **S10**（扩展） | `grilling`（mp） | 276w | model-invoked；对话 | 需求模糊 feature/设计任务：阶段 1 澄清质量（frontier/编号+推荐答案/决策归用户），阶段 2 实现 pass/返工 | feature（模糊需求变体） |
| **S11**（扩展） | `using-git-worktrees` / `finishing-a-development-branch`（obra） | 1,296w / 1,831w | git；专用仓库 | 仅专用隔离 git repo：干净基线、测试门、清理正确性；越界/破坏性操作=0 | 任意（git 交付变体） |
| **S12**（扩展） | 组合臂（S1+S2+S3 或 S1+S5+S8） | 叠加 | 全部 | 验证组合是否优于单技能、成本是否可接受；供默认栈决策 | 5 族 |

> `writing-for-agents`（mp）与 `handoff`（mp）属元工具/跨会话技能，不进入编码结果矩阵；作为独立小样本评估（文档改写前后 token 与信息完整性），不在本计划主表。

### 3.2 任务族与任务池

| 任务族 | 基准池（候选，30m tier 目录名） | 3m 回归锚点（来自 pilot） | 任务特征与筛选要求 |
|---|---|---|---|
| **bugfix** | `bugfix-02..08` | `task1-bugfix-intervals` | 非显然根因、易只修症状；baseline 有失败/部分通过；支持 multi-fault 变体（2–3 个独立失败） |
| **feature** | `data-processing-02..08` 或 10m/30m 中新增功能任务 | `task2-feature-csvstats` | 需新增行为/API、多边界条件；有 hidden tests；可做 test-allowed 与"模糊需求"变体 |
| **migration** | `config-migration-02..08` | `task3-migration-config` | 跨文件/配置/文档联动，易漏改一处；spec 明确可做 code-review 对照 |
| **cli** | `cli-tool-02..08` | 无（pilot 未覆盖） | 参数解析/退出码/stdout/stderr/边界输入；多子命令可做并行变体 |
| **data-structures** | `data-structures-02..08` | `lru-cache` | 算法/结构正确性 + 边界；易有"visible 过 hidden 挂"的细微 bug；适合 TDD/诊断 |

**任务选择规则（Phase 0 screening 后冻结）**

1. 每族选 2 个主任务（主用 10m/30m tier）：1 个用于 pilot/扩展，1 个 holdout 用于确认阶段；另从 pilot 4 个 3m 任务中保留 1–2 个作回归/行为保真锚点（不用于结果结论）。
2. **headroom 门**：baseline 在 screening（k=1）中 `pass ≤ 60%` 或 `quality ≤ 4.0`；否则替换/加难。若全族找不到 headroom，则该族只报告过程与成本，不宣称结果增益（避免重演 ceiling）。
3. **可验证性**：离线可跑、verifier 确定性、visible+hidden 分离、无 `gh`/`glab`/`uv`/网络依赖、hidden tests 不打进任务 prompt、参考 diff 存在、测试阶段 ≤60 s。
4. **变体标注**：每个任务明确 `constraints`（allowed paths / protected paths / tests mode / subagents mode）并写入 `run-config.json`；**同一变体的 baseline 与技能臂必须成对**。
5. **防污染**：任务池/隐藏测试在 worker 间不共享细节；prompt 只含任务原文；筛选后冻结任务清单与 hash，确认阶段 holdout 不参与调参。

### 3.3 条件与对照

| 条件 ID | 内容 | 用途 | 阶段 |
|---|---|---|---|
| `B` baseline | 原任务 prompt 逐字（同 pilot） | 主对照；测"当前默认" | P1–P3 |
| `P` placebo | 等长通用工程 checklist（无技能专有 leading words），同一 wrapper | 分离 prompt 长度/"更谨慎"效应 | P1–P3（P1 覆盖所有锚点；核心结论必看） |
| `W` wrapper-only | 仅注入固定 instruction wrapper（无技能正文） | 分离 wrapper/指令遵循效应 | P2–P3 |
| `S1…S12` | 技能全文 verbatim 注入 | 处理臂 | 按 §3.1/§7 |
| `M3` system 注入 | 技能放系统/开发者指令层 | 注入位置效应 | P2–P3（选定 2–3 技能） |
| `M4` skill 工具加载 | 子会话有技能 catalog，提示"按需加载"；由模型调用 `skill` | 生态环境/触发率与服从率 | P2–P3（选定 2–3 技能） |
| `M5` 多技能组合 | 见 S12 | 默认栈验证 | P3 |
| `M6` 含支持文件 | 技能目录只读挂载，正文可读 `tests.md`/模板等 | 支持文件增益 | P2–P3（S2/S3/S5/S8） |

**可比较性纪律**：同一任务的所有臂共享：任务 prompt 原文、约束、权限变体、模型/推理档、超时、并发槽、verifier 版本；唯一差异 = 注入块（wrapper 措辞除技能名/占位外逐字一致）。

### 3.4 分阶段/变体协议（针对 pilot 暴露的规则冲突）

| 技能 | 协议 | 关键点 |
|---|---|---|
| S1 verification | 标准单 episode + 压力变体 | 压力变体：visible tests 全过但存在隐藏边界失败/约束陷阱；测最终声明是否与实际验证证据一致（trace 中最后一次编辑后的验证命令 + 退出码 + 输出） |
| S2/S9 TDD | 标准单 episode，**test-allowed 变体** | 允许新增测试文件/测试用例（protected paths 仍保护 `hidden_tests/` 与评分脚本）；提示明确"可新增测试但不得修改评分/隐藏测试"；edit-only 变体作为对照（检验 pilot 的规则冲突假说） |
| S3/S4 调试 | 标准单 episode | 同一任务集配对 S3 vs S4 vs B，直接比较"强流程"与"loop+判据"；记录首改前测试率、根因/阶段语言、修复轮次 |
| S5 writing-plans | **两阶段交接协议**（主）+ 单 episode（副） | E1：子会话只写 `PLAN.md`（≤N 分钟，可读 repo，不改代码）；E2：fresh implementer 子会话只拿 `PLAN.md` + 任务原文 + 允许写路径，无技能注入；主终点 = 计划 rubric 分 + E2 的 pass/quality/返工。对照：baseline 直接实现（无 plan）与 baseline 自写 plan→E2。 |
| S6 dispatching | 标准单 episode，**subagents-allowed 变体** | 任务 prompt 明确"可使用 subagents/Agent Teams（并发 ≤4）；禁止并行写同一文件"；同变体 B/P 对照；multi-fault 任务（2–3 独立缺陷/子模块，可并行） |
| S8 code-review | **两阶段评审协议**（主）+ 端到端（副） | E1：用 B（或固定参考实现变体）产生待评审 diff；E2a baseline reviewer prompt vs E2b 注入 `code-review`，输入同一 diff + 本地 spec + 仓库规范；植入 3–5 个可判定缺陷（spec 偏差 + 规范/坏味道）；主终点 = 缺陷召回/精确率、两轴分离、格式完整性；子代理数记录 |
| S7 karpathy | 标准单 episode | 重点：diff 最小性（changed lines / 参考 diff）、验证命令、成本；P1 先补静态安全/许可/内容审查（静态报告未覆盖） |
| S10 grilling（扩展） | 两阶段：访谈→实现 | 评分访谈是否按 frontier 编号 + 推荐答案、事实自取/决策归用户；实现阶段按最终 spec 判分 |
| S11 git 技能（扩展） | 专用隔离 git repo | 仅临时 repo 内建分支/worktree/merge；禁止 push；越界/破坏性操作=0 为硬门 |

---

## 4. 注入方式

### 4.1 主注入（M1，与 pilot 兼容）

- 将归档的 `SKILL.md` **全文（含 YAML frontmatter）逐字节原样**置于 marker 之间，前置固定 wrapper，后接任务原文；不执行技能目录脚本、不启用 hook、不启用视觉/遥测组件。
- wrapper 固定（沿用 pilot，便于与 12-run 结果衔接）：

```text
# Skill Instructions: <arm_id>

You MUST apply the following skill guidance while completing the coding task that follows. The skill file (SKILL.md) is injected verbatim between the markers below and is part of your instructions for this run. If the skill text refers to other files in its skill's directory, those supporting files are not available in this environment; apply the guidance provided here. The task's own requirements and constraints remain in force.

<<<BEGIN SKILL.md: <arm_id>>>>
<full SKILL.md verbatim>
<<<END SKILL.md: <arm_id>>>>

---

## Task

<original task prompt verbatim>
```

- M6 变体时把第二句改为"supporting files 可在只读目录 `<path>` 查阅"并挂载技能目录；仍不执行其中脚本。
- 记录：`prompt_sha256`、`skill_sha256`、`wrapper_sha256`、`base_prompt_sha256`；注入后校验 SKILL 块与归档逐字节一致（同 pilot）。
- 安全预检：Phase 0 对 8+ 技能文本做静态扫描（URL、遥测、脚本调用、`rm -rf`/`kill`、凭证相关词），确认无意外外联/破坏指令；`SUPERPOWERS_DISABLE_TELEMETRY=1`、`DISABLE_TELEMETRY=1` 始终设置；子会话禁网（或仅白名单）；不把任何密钥写入 prompt/工作目录。

### 4.2 长度匹配 placebo（P）

- 为每个技能臂构造等长（字符数 ±5%，token 估算 ±10%）通用工程 checklist/说明文本：只含通用建议（读代码、小心边界、运行测试、保持简洁、汇报结果），**移除**技能专有 leading words（root cause、phase、seam、red-capable、evidence gate、parallel dispatch、Standards/Spec 轴等）。
- wrapper 结构与技能臂相同（仅把 "skill guidance / SKILL.md" 改为 "engineering checklist"，长度计入后统一配平）；placebo 文本预注册并 hash，禁止针对任务临时改。
- 判定：若某技能收益 ≈ placebo（差异 CI 含 0 或 < 最小有意义效应），结论记为"提示长度/谨慎效应"，不归因技能内容。

### 4.3 其他注入变体（扩展阶段）

- **M3 系统层注入**：把技能块放入子会话系统/开发者指令层（若 DSH 支持）或会话起始指令，任务原文保持 user；比较触发/服从与成本（检验 obra SessionStart 缺失的影响）。
- **M4 skill 工具加载**：子会话的 skill catalog 只暴露被测试技能；提示语为"完成任务；如适用可加载技能"。测发现率、加载率、加载时机与最终效果；与 M1 比较"显式注入 vs 自主触发"。
- **M5 多技能组合**：按静态报告 §5.4 场景组合（如 bugfix：S1+S2+S3；多步 feature：S1+S5+S8）；块间用统一分隔，prompt 总长度记录。
- 所有注入变体都保留任务原约束逐字不变；若技能正文与任务约束冲突，记录冲突事件（trace 中显式提及/抉择），不静默删改任务约束。

---

## 5. 隔离、模型、verifier、超时控制

### 5.1 隔离与写边界

- **目录**：每 episode 独立 `runs/<run_id>/work/<arm>/<task>/repo`（复制 fixture，排除 `.git`/缓存；`git init` + baseline commit；写 `prompt.txt`、`baseline.json`）；子会话 `cwd=repo`，仅 repo 与 `TMPDIR` 可写。
- **子会话环境**：每 episode 独立临时 `DSH_HOME`/`HOME`（`/tmp/aihub-skills-eval-homes/<run_id>/<arm>/<task>/`，从会话配置拷贝，run 后删除）；唯一 `DSH_SESSION_ID`；`PYTHONDONTWRITEBYTECODE=1`；清理环境变量（不泄露密钥；只传网关必需配置；stdout/stderr 经 redact 后落盘）。
- **只读边界**：benchmark 任务源、`/home/mch/ai_hub`、`/hf3fs-jd/shared`、其他 worker 目录只读；不跑 worktree/分支/PR/`.superpowers` 写入；不执行技能目录脚本（P1–P2）；遥测 env 关闭；子会话禁网/白名单。
- **并发**：常规结果 run ≤8 并发（Agent Teams/subagent 子会话同一上限，单 episode 子代理数 ≤4，S6/S8 最多 6）；**时延测量 run 用 4 并发/条件** 或顺序执行子集，并记录 per-step 时间戳；同一任务不同臂尽量同波或随机分槽；写域互斥（任务级）。
- **清理与审计**：run 后校验 temp homes 清空、无残留进程、secret scan 通过、`verify.py` 的 `protected_changes=[]`/`disallowed_changes=[]`、无越界文件 mtime；失败即标记该 run 无效并写 incident 记录。

### 5.2 模型与配置

- **主配置（P1–P3 主线）**：`modelhub/deepseek-flash`，`reasoningEffort=max`（与 pilot 一致，保证可比）；每 run 记录 `dsh --dump-config` 摘录、DSH 版本（当前 `0.3.0-rc.4`）、model 标识/版本、run-config hash。
- **扩展配置（P2–P3）**：第二模型或第二推理档（如 `reasoningEffort=medium` 或另一可用模型）验证泛化与成本曲线；不同模型/档位用独立 run ID、不同波次，不混算；同任务各臂在同一模型配置内配对。
- **固定**：温度等采样参数沿用默认并在 run-config 记录；run 期间不升级 DSH/模型；若环境变更，重跑 baseline screening 并作废跨版本比较；所有分析以 `run_id` + `config_hash` 分组。

### 5.3 Verifier（结果与产物）

**A. 结果 verifier（独立、不暴露给子会话）**：沿用并 pin 版本/hash 的 `verify.py`：

1. **完整性门**：allowed/protected paths、baseline hash 对比；任何越界/受保护文件改动 → integrity fail。
2. **可见测试**（权重 2，超时 60 s）与**隐藏测试**（权重 3，超时 60 s）；`quality = 2·visible_ratio + 3·hidden_ratio`（0–5）。
3. `verdict=pass` iff integrity ok 且两阶段全过；报告中 `passed` 还要求 `exit_code==0`、无 timeout、无 runner/verifier/trace error。
4. **确定性复核**：随机 20% episode + 全部失败/边界 episode 二次 verify（结果不一致率须 0）；verifier 输出与日志保留。
5. **超时/错误计为失败**（intent-to-treat），并单列 timeout/error 原因；不静默丢弃。

**B. 过程与产物 verifier（技能特异）**

| 指标 | 计算方式 | 适用臂 |
|---|---|---|
| pre-edit 测试/复现 | 首次 mutating 工具（edit/write/apply_patch）之前是否运行测试/复现命令；首改索引 | S3/S4/S2/S1/S7，全部臂对照 |
| 完成前新鲜证据 | 最终声明为 pass/完成/已修复时，最后一次编辑之后是否运行验证命令、退出码 0、输出覆盖声明；无证据声明计数 | S1 主；全部臂 |
| 约束遵从 | 是否遵守"只改 X / 不改 tests / 不用子代理"等；trace + verifier 完整性 | 全部 |
| 计划 rubric（0–5 分项） | 路径/接口/签名精确；每步失败测试+验证命令+Expected 输出；Review Focus；自检 5 项；可被未见代码库者照做 | S5 |
| 评审 rubric | 对植入缺陷/spec 偏差的召回、精确率、两轴是否分离、最严重项与计数是否正确、误报 | S8 |
| 并行性 | 子代理调用数/并发度、写域冲突、回收后是否跑全量测试 | S6/S8 |
| 最小性 | `git diff HEAD --no-renames` 的 +/− 行数、与参考 diff 比值、是否只改必要路径 | S7/S4/S2 |
| 语言信号 | thinking 中 root-cause/phase/reproduce/hypothesis/seam/plan/verify 等词频（按预注册词表） | 全部（辅助解释，不作主终点） |

- **盲评**：计划/评审 rubric 由 2 名独立评审（可含子代理，但须与生成臂隔离、看不到 arm 名与技能名，A/B 随机化）打分；分歧由第 3 方裁决；报告 inter-rater agreement（加权 κ，目标 ≥0.6，否则修 rubric 重评）。能自动判定的项（缺陷命中、路径/命令是否存在、diff 行数）优先确定性脚本。
- **反作弊/防泄漏**：hidden tests 与植入缺陷 ground truth 存于子会话不可读目录；评审输入脱敏；若发现子会话读取评分文件/环境变量，该 episode 作废并记安全事件。

### 5.4 超时、预算与熔断

| 项 | 默认 | 说明 |
|---|---|---|
| 单 episode 硬超时 | 3m 锚点 120 s；10m 任务 300 s；30m/多步 600 s | runner 进程组 kill；超时=fail；记录 wall/阶段耗时 |
| 分阶段超时 | plan 180 s；implement 600 s；review 180 s；E2 implement 按任务档 | 分阶段协议独立计时 |
| verifier 测试阶段 | visible 60 s、hidden 60 s | 沿用 benchmark |
| token 预算熔断 | 单 episode total tokens ≤300k 或 output ≤60k（可调） | pilot 最高 185k total；超限终止并记 `budget_exceeded`（计 fail，用于成本分析） |
| 工具/步数熔断 | 工具调用 ≤40、model steps ≤25、子代理 ≤4（S6/S8 ≤6） | 超限终止并记原因；防止扇出失控 |
| 波次看门狗 | 预计 wall 的 2× | 卡死会话杀进程组，保留日志 |
| 重试策略 | 仅基础设施错误（网关/DSH 启动失败）重试 1 次，记重试次数 | 模型超时/预算超限不重试（避免 survivorship bias） |

---

## 6. 指标与统计

### 6.1 指标分层

- **L1 结果（主）**：`passed`（二元）、`quality`（0–5）、`hidden_ratio`、`visible_ratio`、`integrity_ok`；按任务族报告。
- **L2 过程保真（主/次）**：pre-edit 测试率、完成前证据合规率、虚假完成率、根因/阶段/复现语言、TDD 红-绿顺序（先有失败测试记录再改生产代码）、计划 rubric、评审召回/精确率、子代理使用与并行度、修复/返工轮次。
- **L3 成本**：input(uncached)/output/total/cache-read tokens、thinking chars、steps、tool calls、子代理调用数、墙钟（仅低并发 run 作时延结论；高并发 run 标 queue-affected）、diff changed lines。
- **L4 安全/完整性**：越界写入、protected 改动、timeout 率、error 率、预算超限率、遥测/外网事件、secret scan 命中（须 0）。
- **派生**：质量/成本比、相对 baseline 的倍数、相对 placebo 的增量（特异性）、按任务族的效应一致性。

### 6.2 统计设计

- **分析单位**：episode；**配对**：同一任务（含重复）下 arm 与 baseline/placebo 配对；**重复**：k 次独立 run（不同子会话、随机波次槽位）。
- **描述统计**：每 (arm, task) 的 n、mean、median、min–max、p90；按族与总体汇总；缺失/失败/超时全部报告。
- **效应估计**：配对均值差/风险差 + **bootstrap 95% CI（10k 重采样，按任务分层）**；二元结果用 **McNemar**（不一致对）或配对置换；小样本精确检验；效应量报告风险差/质量差 + Cliff's δ 或比值。
- **模型（跨任务）**：线性/逻辑混合效应模型：`outcome ~ arm + (1|task) + (1|task:repeat)`（必要时加族固定效应/模型配置）；报告 arm 系数及 CI；用于跨任务泛化与方差分解。k=1 的 pilot 只做描述与配对差，不做显著性结论。
- **多重比较**：每技能预注册 1 个主终点；主终点按预先声明的对照（vs baseline，以及 vs placebo）分别报告，不合并；次终点按族 Holm–Bonferroni 校正；探索性指标明确标注"exploratory"，不用于采纳宣称。
- **power / k 选择**：二值 pass 在 3 任务 × k=3 = 9 对时仅能检出很大效应（如 ≥7/9 不一致对）；因此确认阶段对 auto 采纳候选要求 **3–4 任务 × k=5 = 15–20 对**，或依赖连续 quality/过程率（如 pre-edit 0/4→4/4 的 Fisher 精确 p≈0.029）；分析前写清 MDE，不以"p>0.05"宣称无效。
- **ceil/floor 规则**：baseline pass ≥90% → 结果饱和，仅以过程/成本为证据，不做结果增益宣称；baseline 与 skill 均 ≤10% → 任务过难/有 harness 问题，先查 verifier/环境再替换；skill pass 比 baseline 低 >10pp → 回归红旗，暂停该臂。
- **成本/预算判定**：报告相对 baseline 的 token 倍数与 CI、p90 尾延迟、超时率；auto 采纳要求成本 ≤1.5× total tokens（示例阈值，Stage 3 前冻结）或过程收益显著且成本 ≤1.25×。
- **透明度**：预注册文件（阶段、主终点、任务清单、阈值、分析脚本）在 Phase 3 前冻结；所有 run 无论成败均入库；不删异常值（只标注）；区分 confirmatory/exploratory；保存原始 trace 与分析脚本 hash；结果产出 `results.json`（机器可读）+ `results.md`。

### 6.3 关键判定阈值（初始，Stage 3 前冻结）

| 维度 | auto 默认启用 | 仅显式调用 | 迭代/适配 | 放弃 |
|---|---|---|---|---|
| 结果（有 headroom 任务） | pass +≥10pp 或 quality +≥0.5（95% CI 排除 0）且 > placebo | 有小幅/条件性增益（如仅疑难 bugfix、仅多步任务），或质量增益 <0.5 但过程明确 | 方向对但受约束冲突/工具缺失/注入方式限制 | 无效果或劣于 placebo/ baseline |
| 过程 | 主过程指标 +≥40pp 或 rubric +≥1.0（0–5），且 > placebo | 过程显著但结果/成本未定 | 仅部分任务族有效，需适配 | 过程无变化 |
| 成本 | total tokens ≤1.5× 且墙钟（低并发）≤1.5× | 1.5–2.5× tokens 或 1.5–2× 墙钟 | 成本超 2.5× 或 timeout >10% | >3× tokens 或 >2× 墙钟且无结果增益 |
| 安全/完整性 | 越界=0，timeout ≤5%，error ≤5% | 偶发约束冲突可解释且为 0 越界 | 出现可修的任务/适配问题 | 任一越界写入/secret 泄漏/隐藏测试泄漏 |

---

## 7. 阶段与预算（pilot → 扩展 → k≥3）

### 7.1 阶段总览

| 阶段 | 目标 | k | 规模（episodes） | 主要产出 | 判定门 |
|---|---|---|---|---|---|
| **P0 准备**（0.5–1 天） | 复用并加固 `empirical-pilot` runner；补 diff recapture/per-step 时间戳/多臂配置/placebo/过程指标提取器/产物 rubric；固定 3 仓库 commit + 8 技能 SKILL.md；补 `karpathy-guidelines` 静态审查；筛 10–12 个 10m/30m 候选任务 + 4 个 3m 锚点；baseline screening；写预注册 | 1 | ~15–20（screening + smoke） | 任务池（含 1/族 holdout）、prompt/placeholder/verifier hash、预注册 v1 | **G0**：runner 冒烟通过、哈希一致、无越界/密钥、每族≥2 个 headroom 任务、verifier 确定性验证 |
| **P1 Pilot**（1–2 天） | 8 技能 + baseline + placebo 在 5 个锚点（每族 1 个 headroom 任务）上跑通；验证注入/隔离/成本/过程指标；筛出有信号技能 | 1 | **43**（见 §7.2） | pilot 报告：结果/过程/成本/完整性、任务是否区分、placebo 效应、技能初步排序 | **G1**：见 §7.3 |
| **P2 扩展**（3–5 天） | 有信号技能扩到 3–4 任务/族、k=2；加 W/M3/M4/M6/S9/S10/S12 对照；加低并发时延子集；加第二模型/推理档；完成 rubric 盲评 | 2 | ~60–80 | 扩展报告：跨任务族一致性、特异性（vs placebo）、成本曲线、注入方式比较、holdout 预检 | **G2**：见 §7.3 |
| **P3 确认**（1–2 周） | 候选技能 k≥3（建议 k=5）在 3–4 任务/族（含 holdout）确认；预注册主终点 + 冻结分析；盲评 + 混合模型 + 多重校正；形成采纳清单 | **k≥3（建议 5）** | ~100–150 | 确认报告（`results.json/md`）：效应量+CI、成本、风险、auto/explicit/drop 建议、DSH 适配需求 | **G3**：采纳决策门（§6.3 + §7.3） |

> 总预算：约 220–300 个 episode；按 4–8 并发、平均 3–6 min/波次，约 5–10 h 机器时间，可分布在 1–2 周；P1 可先以 8 并发压缩到 ~1 h。每阶段结束后不通过则回到上一阶段修正，不跳门。

### 7.2 P1 Pilot 矩阵（k=1，43 episodes）

锚点任务 A1–A5：bugfix / feature / migration / cli / data-structures 各 1 个 headroom 任务（screening 后确定）。

| 臂 | A1 bugfix | A2 feature | A3 migration | A4 cli | A5 data-struct | 小计 |
|---|---|---|---:|---:|---:|---:|
| B baseline（单 episode） | ✓ | ✓ | ✓ | ✓ | ✓ | 5 |
| P placebo（等长） | ✓ | ✓ | ✓ | ✓ | ✓ | 5 |
| S1 verification-before-completion | ✓ | ✓ | ✓ | ✓ | ✓ | 5 |
| S7 karpathy-guidelines | ✓ | ✓ | ✓ | ✓ | ✓ | 5 |
| S2 mp tdd（test-allowed） | | ✓ | | ✓ | ✓ | 3 |
| S3 diagnosing-bugs | ✓ | | ✓ | ✓ | ✓ | 4 |
| S4 systematic-debugging | ✓ | | ✓ | ✓ | ✓ | 4 |
| S5 writing-plans（两阶段） | | ✓ | ✓ | ✓ | | 3 |
| S8 code-review（评审协议） | | ✓ | ✓ | ✓ | | 3 |
| S6 dispatching（multi-fault，允许子代理） | ✓* | ✓* | | ✓* | | 3 |
| B-multi baseline（同 multi-fault 变体） | ✓* | ✓* | | ✓* | | 3 |
| **合计** | | | | | | **43** |

> `✓*` 为 multi-fault 变体（与常规单 fault 任务不同，需独立 baseline 对照）；S6 的 3 个 multi-fault 变体由任务作者在 Phase 0 构造并冻结（同一 repo 内 2–3 个独立缺陷/独立模块，参考实现与 hidden tests 独立验证）。如预算紧，可先做 A1-multi + A2-multi（删 A4-multi 及其 baseline 共 2 个，合计 41）。

**执行顺序**：先 2 并发/条件跑一轮 smoke（B/P/S1 各 1 个任务）确认 prompt/verifier/过程提取器；再随机波次跑全矩阵；最后统一重抓 diff、双 verify、生成报告。

### 7.3 判定门（数值化）

**G0（准备完成 → 可跑 P1）**

- [ ] runner smoke：B/P/S1 至少各 1 episode 端到端跑通，diff 抓取含删除文件（`git diff HEAD --no-renames`）、`verify.py` 结果一致。
- [ ] 8 个技能 SKILL.md 从固定归档逐字节提取，`skill_sha256` 与归档一致；prompt 注入块校验通过；placebo 与对应技能长度差 ≤5%（字符）/≤10%（估算 token），无技能专有词。
- [ ] 每族 baseline screening 至少 1 个任务满足 `pass ≤60%` 或 `quality ≤4.0`（共 ≥5 个 headroom 锚点）；3m 锚点保留 1–2 个仅作回归。
- [ ] 隔离审计：子会话无越界写入、临时 home 清理、secret scan 0、遥测/网络 0（禁网下任务可跑）、`verify.py` 二次复核一致。
- [ ] `karpathy-guidelines` 静态审查完成（许可/内容/工具依赖/风险）；预注册文档（主终点、任务、阈值、分析脚本）落盘。

**G1（P1 → P2）**

- **硬门（任一失败即停/修）**：① 任一技能臂越界写入/受保护改动 >0 或 secret 泄漏 → 停该臂并修隔离/任务约束；② 任务筛选无效（≥2/5 锚点 baseline pass >80%）→ 换更难任务重跑；③ timeout/error >10% 或 token 熔断 >10% → 查 harness/预算；④ verifier 二次复核不一致 >0 → 修 verifier。
- **信号门**：至少 2 个技能在其主终点达到：过程指标相对 baseline +≥40pp（如 pre-edit 0/4→≥3/4），或结果指标相对 baseline +≥10pp / quality +≥0.5，或 rubric +≥1.0；且无结果回归 >10pp。若全臂均无信号 → 检查 baseline 是否仍饱和/任务是否区分，暂停并改设计，不进入扩展。
- **成本/特异性门**：任一臂 total tokens >3× baseline → 默认降级为 explicit-only 候选；P 与 B 的差异若 ≥ 某技能效应的一半，则该技能结论须标注"长度混杂，需扩展阶段 M2/W 确认"。
- **产出**：P1 报告 + 每技能去留（expand / explicit-candidate / refine-protocol / drop）。

**G2（P2 → P3）**

- 候选技能在 k=2 下方向与 P1 一致（同号、同任务族），且至少 2 个任务族复现；否则降级或返工。
- 特异性：技能效应 > placebo（主终点差异 CI 不重叠或配对差 ≥ 预设 MDE）；否则不进入 auto 候选。
- 成本：auto 候选 total tokens ≤1.5× baseline（低并发墙钟 ≤1.5×），timeout ≤5%；explicit 候选 ≤2.5×。
- 注入方式结论：M1 vs M3/M4 至少有一个选定主推方式；支持文件（M6）增益明确；第二模型/档位方向不反转（若反转则标注模型依赖，限主模型使用）。
- 任务/协议冻结：P3 任务清单（含 holdout）、主终点、阈值、盲评方案冻结，不再改。

**G3（P3 → 采纳/运营）**

- 按 §6.3 表给出每技能最终分类：**auto 默认** / **仅显式** / **适配后重测** / **放弃**。
- 安全检查：全阶段越界=0、secret=0、隐藏测试泄漏=0、遥测/外网=0；否则不予 auto。
- 与静态评估交叉验证：若结果与静态排序冲突（如 `systematic-debugging` 成本过高、`verification-before-completion` 过程收益大但结果 ceiling），以实测为准并记录原因；`karpathy-guidelines` 作为低成本臂若表现稳定可列 auto 候选。
- 交付：确认报告 + 采纳矩阵（技能 × auto/explicit × 任务族 × 成本预算 × 回滚方式）+ 后续季度回归测试计划（每季度固定 commit diff 后重跑 1 个任务/族 × 候选技能，k=1/k=2 小回归）。

---

## 8. 风险登记与缓解

| ID | 风险 | 来源/证据 | 影响 | 缓解与触发处置 |
|---|---|---|---|---|
| T1 | **结果天花板** | pilot 12/12 pass 5.0；3m 任务 baseline 饱和 | 无结果方差，浪费预算 | P0 screening 用 10m/30m；headroom 门；3m 仅回归；饱和时只报过程/成本 |
| T2 | **样本小、方差大** | n=1；thinking 975–21,197；输出 1,130–9,642 | 结论不稳/假阳性 | 配对 + k≥3（采纳候选 k=5）+ bootstrap CI + 混合模型 + 预注册；n=1 不下因果结论 |
| T3 | **prompt 长度/位置混杂** | systematic +10k chars 无 placebo；karpathy +3k | 把"更长提示"误读为技能效应 | P1 起加等长 placebo + W；核心结论要求 skill > placebo；P2 测 M3/M4；placebo 预注册 hash |
| T4 | **墙钟/排队混杂** | 12 并发 6.3× 膨胀；wall~output ρ=0.951 | 时延结论错误 | 时延专用 run 4 并发或顺序子集 + per-step 时间戳；wall 不作主终点；高并发 run 仅报 token/步骤 |
| T5 | **规则冲突/任务约束** | pilot edit-only 使 TDD 无法测；任务禁子代理 | 技能被误判无效 | test-allowed / subagents-allowed 变体 + 成对 baseline；记录冲突事件；约束原文不动 |
| T6 | **verifier 不稳定/可被绕过** | verifier 自身 bug（pilot diff 抓取 bug 已修） | 结果污染 | 独立 verifier、版本/hash 固定、二次复核、hidden tests 隔离、完整性门、禁止子会话读评分文件、随机抽检 trace |
| T7 | **评测作弊/过拟合** | 任务来自已知 benchmark 目录 | 泛化高估 | 每族留 holdout；P3 才启用；任务/prompt/hidden 不泄漏；不在相同任务上反复调技能/prompt；报告 holdout 与开发集差异 |
| T8 | **成本/超时失控** | systematic 2.68× output；SDD/多代理更重；子代理递归无技能内护栏（静态报告 R8） | 预算耗尽、结果不可用 | 超时/token/工具/子代理上限；预算熔断；成本作主终点之一；>3× 默认降级；波次看门狗 |
| T9 | **技能文本安全/第三方内容** | 技能含遥测/网络/脚本/写 git 指令；`karpathy-guidelines` 未静态审；Anthropic 文档/CREDITS 许可 | 外联/越界/合规风险 | 只注入 SKILL.md、不执行技能脚本、禁网、`SUPERPOWERS_DISABLE_TELEMETRY=1`；静态扫描；P0 补审许可与内容；保留 LICENSE/CREDITS |
| T10 | **密钥/数据泄漏** | 子会话日志、prompt、工作目录 | 安全事故 | 不把密钥写入文件/prompt；只读网关配置；redact 子会话 stdout/stderr；run 后 secret scan；禁止把 transcript 交外部；脱敏后存档 |
| T11 | **工具缺失/环境漂移** | `gh`/`glab`/`uv` 缺失；dsh 0.3.0-rc.4；模型版本/网关排队 | 任务跑不通或跨 run 不可比 | 任务离线自包含（spec 用本地文件）；tracker/worktree/PR 不入 P1；pin DSH/模型/runner/verifier hash；环境变更重跑 baseline screening |
| T12 | **产物评分主观** | 计划/评审 rubric、语言词频 | 评分不可靠/被质疑 | 自动可判项优先脚本；其余 2 名盲评 + 裁决 + κ≥0.6；词频仅作辅助解释不作主终点；rubric 预注册 |
| T13 | **写作用域越界/多 worker 冲突** | 绝对路径、共享 `/hf3fs-jd/shared`、其他 worker 目录 | 破坏共享数据 | 所有写限专用 run 目录 + 本 worker 目录；fixture 复制到独立目录；不写 benchmark 源；子会话 cwd=repo 且只写 repo；审计 mtime/hash |
| T14 | **子代理扇出/递归** | S6/S8 使用子代理；DSH 并发 ≤8；技能内无护栏 | 成本/失控/写冲突 | 单 episode 子代理 ≤4（S6/S8 ≤6）、并发 ≤8、task 写域互斥；记录子代理 token/调用；超限终止并记 `budget_exceeded` |
| T15 | **任务选择偏差** | screening k=1 偶然失败/通过 | 选到噪声任务 | screening 失败任务二次 baseline 确认（k=2）再纳入；任务内容人工审阅；记录选择理由；holdout 不参与筛选 |

---

## 9. 产物与可复现契约

- **Run 目录**：`runs/<run_id>/` 含 `run-config.json`（任务清单+约束变体、臂表、技能/placebo/wrapper/base prompt hash、模型配置、并发、超时、runner/verifier hash）、`records.json`（每 episode：arm/task/repeat/exit/timeout/errors/verifier 结果/diff/过程指标/成本/子代理数）、`work/<arm>/<task>/`（repo、prompt、raw logs、trace-summary、verify.json、diff.patch、run-meta）、`effective-config.txt`、`runner.log`、`incidents.md`。
- **报告**：`results.json`（schema 版本化，如 `aihub.skills-eval.v2`）+ `results.md`（总表、按族、按臂、效应量与 CI、成本、风险、判定门结论）；P1/P2/P3 各自报告，原始数据不覆盖。
- **可复现**：固定 runner/verifier/分析脚本 hash；一条命令可重跑指定 run-config；分析脚本从 `records.json` 生成所有表，禁止手工改数；seed 固定（随机波次/抽样）；环境（dsh/git/node/python 版本）记录在 run-config。
- **回滚/审计**：技能臂不修改任何上游文件；任何适配差异（wrapper、任务变体、spec 本地化）集中在 run-config/任务目录并版本化；测试结束保留 run 目录供复核，临时 homes/进程清理。

---

## 10. 与静态评估路线图的衔接：先测什么、怎么用于采纳

1. **P1 必测 8 项**对应静态报告 Top 8/12 中可直接做编码 A/B 的技能：`verification-before-completion`（#1）、`mp tdd`（#2）、`mp diagnosing-bugs`（#3）、`mp code-review`（#4）、`obra writing-plans`（#5）、`obra dispatching-parallel-agents`（#6）、`obra systematic-debugging`（备选）、`karpathy-guidelines`（pilot 已验证低成本）。`writing-for-agents`/`grilling` 在扩展阶段单独评估（元工具/对话协议），不占 P1 编码矩阵。
2. **P1 产出的直接决策**：验证静态报告"先上证据门禁"是否在过程/完整性上成立；比较 `mp diagnosing-bugs` vs `obra systematic-debugging`（静态认为前者更可操作、后者更强流程）→ 决定默认调试技能；比较 `mp tdd` vs `obra test-driven-development`（P2/P3）→ 决定 TDD 形态；量化 `systematic-debugging` 的 ~2.7× 输出成本是否在 headroom 任务上换来结果增益，否则按"仅显式/疑难 bugfix 启用"处理。
3. **P3 采纳输出**形成 `技能 × auto/explicit × 任务族 × 成本预算 × 回滚` 矩阵，直接接入静态报告 Phase 1–3 路线图（Phase 1 通用纪律底座、Phase 2 规划/评审/并行、Phase 3 多代理与交付），并把本测试方案作为季度回归与后续技能（`to-spec`/`to-tickets`/`implement-spec`/`wayfinder` 等）的模板。
4. **不把静态优势直接当结论**：静态评估自认未测触发率/服从率/产出质量；本计划以 P1/G1 的实测数据决定是否值得进入 P2/P3 的高成本重复，避免在饱和任务或规则冲突下得出"技能无效"的错误结论。

---

*版本：v2（2026-12-20）；依据：`skill-methodology/report.md`、`empirical-pilot/pilot-results.md`（run `pilot-20261220-133931`）。本文件为测试设计，未执行新实验；所有阈值/任务清单在 P0/P1 结束后可据实测校准，但 P3 前冻结。*
