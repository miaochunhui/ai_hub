# obra/superpowers 与 mattpocock/skills 系统化静态评估报告

> **评估者**：AIHub 独立下属 DSH worker `skill-methodology`（工作目录 `/hf3fs-jd/data/tmp/aihub-skills-test-20261220/workers/skill-methodology`，实际解析为 `/3fs/research3fs/data/tmp/aihub-skills-test-20261220/workers/skill-methodology`）
> **评估对象**：[obra/superpowers](https://github.com/obra/superpowers) 与 [mattpocock/skills](https://github.com/mattpocock/skills) 的固定提交归档
> **方法**：仅静态评估（解压归档、校验 SHA256、解析全部 SKILL.md 与支持文件/脚本/测试/manifest、统计跨技能引用与工具依赖、精读关键技能）；**未执行**仓库脚本、**未访问**网络、**未修改**仓库或任何共享目录；所有写入仅发生在工作目录。
> **产物**：`report.md`（本文件）+ `report.json`（机器可读完整数据：评分、分类、Top Skills、依赖/风险、DSH 兼容性、采用顺序、54 个技能全量清单）+ `build_report.py`（生成脚本）+ `evidence/`（原始指标）+ `src/`（解压后的仓库副本）。

---

## 0. 摘要（TL;DR）

**核心结论**：两个仓库都是高质量 MIT 开源 skills 资产，但定位互补而非替代：

- **obra/superpowers** 是一套**强制型软件工程方法论**（v7.1.0，15 个技能，约 2.34 万词）。它的护城河是**验证闭环**（`verification-before-completion` + TDD + 系统调试 + 任务级评审 + ledger + 终审）、**多代理工程化编排**（SDD）与**最成熟的跨 harness 适配架构**（15 个 harness 家族、6 份工具映射、porting 指南、零运行时依赖）。代价是：技能长（3 篇逼近其自设 20KB 上限）、行为覆盖强（SessionStart 注入 + `EXTREMELY_IMPORTANT`/`MUST`）、脚本/流程假设子代理 + git worktree、成本高、且自带遥测开关与本地 HTTP 服务。
- **mattpocock/skills** 是一套**组合式工程纪律库**（v1.3.2，39 个技能 = 27 个发布 + 9 个 beta + 3 个冻结）。它的护城河是**清晰度与上下文工程**：极短技能（平均 694 词、中位 596 词）、触发式 description、显式 `user-invoked`/`model-invoked` 二分、leading words 词汇体系、完整的 `writing-for-agents` 方法论；以及精细的验证设计（`diagnosing-bugs` 反馈回路完成判据、`code-review` 双轴评审、TDD 接缝/反模式）。代价是：`to-spec`/`to-tickets`/`triage`/`code-review` 等硬依赖 per-repo setup 与 `gh`/`glab`；24/39 是围绕 slash 命令设计的 user-invoked 技能；多代理执行只给协议、不给脚本；仓库缺少技能行为测试/eval 套件。

### 0.1 评分总览

| 仓库 | commit | 版本 | 许可 | 技能数 | 清晰度 | 可执行性 | 验证闭环 | 可移植性 | 风险（1低–5高） | 采纳综合分* |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| obra/superpowers | `522986dabe61` | 7.1.0 | MIT (© 2025 Jesse Vincent) | 15 | **4** | **5** | **5** | **5** | **4** | **4.35 / 5（87.0%）** |
| mattpocock/skills | `6634aff3416b` | 1.3.2 | MIT (© 2026 Matt Pocock) | 39（27 发布 + 9 beta + 3 冻结） | **5** | **4** | **4** | **3** | **3** | **3.90 / 5（78.0%）** |

\* 综合分 = `0.20×清晰度 + 0.25×可执行性 + 0.25×验证闭环 + 0.15×可移植性 + 0.15×(6−风险)`；权重仅用于采纳优先级排序，不等同绝对质量；量表、依据与证据见 §1 与 §2/§3。风险分越高=风险越大。

### 0.2 对 harness 工作效率最关键的 8 条发现

1. **先上"证据门禁"收益最高**：`obra verification-before-completion` 仅 542 词、零外部依赖、跨 harness 中立，直接击中 agent 最贵失败模式（未验证就宣称完成），应作为 AIHub/DSH 的第一项技能。
2. **TDD 与调试两仓库各有所长**：`mp tdd`（596w）胜在测试质量/接缝/反模式；`obra test-driven-development`（1459w）胜在强制"亲眼看到失败"；`mp diagnosing-bugs`（1403w）的"先建 tight red-capable feedback loop + 完成判据"比 obra 四阶段更可操作，但 obra `systematic-debugging` 的强制流程与配套技术文档可作替代/加强。
3. **计划与多代理编排是 obra 的强项**：`writing-plans` 的模板（精确路径/签名/命令/Expected 输出/自检）与 `subagent-driven-development` 的 fresh implementer + task reviewer + ledger + fix-loop + 终审，是长任务自主执行最完整的开源协议；DSH 的 `subagent`、`todo_write`、后台任务与 Agent Teams 可直接映射，但需改写模型档位选择与工具名。
4. **mp 的清晰度与组合性来自严格的信息架构**：description 全部触发导向（均值 147 字符）、薄编排器 6–191 词、leading words 单一来源、`writing-for-agents` + `SKILL-MECHANICS` 把 context load/cognitive load、pointer、progressive disclosure、leading words、negation 讲透——这套方法论对 AIHub 自身技能/AGENTS/路由提示词建设价值极高，应优先纳入。
5. **DSH 兼容性最大缺口不是工具，而是"调用策略"和"入口"**：两仓库都大量使用 `Skill tool` 语义（DSH 有对应 `skill`），但 mp 的 24 个 user-invoked 技能依赖 `disable-model-invocation` + slash 命令；obra 的自动触发依赖 `SessionStart` 注入 `using-superpowers`（DSH 工具面未见 hook）。若不处理：mp 的 user-invoked 可能误自动触发或不可达；obra 的自动触发退化为 skill catalog 描述触发。
6. **本环境缺 `gh`/`glab`/`uv`**：`gh`/`glab` 缺失直接使 mp 的 GitHub/GitLab tracker 流程退化——应默认本地 markdown tracker（`.scratch/`），或先装 CLI；`uv` 只影响 obra 的 evals 开发脚本，不影响技能运行。核心技能只需 `git`/`bash`；SDD 脚本只需 `bash+git+awk/mktemp`；brainstorming 可视化伴侣需 `node`（本环境 v24.23 可用）。
7. **风险可控但必须设边界**：obra 侧重点：自动行为覆盖、worktree/分支/commit/PR 写入、`.superpowers/sdd` 清理、可视化伴侣遥测（`SUPERPOWERS_DISABLE_TELEMETRY=1` 可关）、高 token 成本；mp 侧重点：setup 改 `AGENTS.md`/`CLAUDE.md` 与 tracker 写入、子代理递归/并发（仓库明确把护栏交给 harness）、in-progress/misc 不稳定性、Claude-only 技能。两者均 MIT；但 obra `writing-skills/references/anthropic-best-practices.md` 收录 Anthropic 文档，mp `pr/CREDITS.md` 近逐字复制 Dex Horthy 的 show-me，对外再分发前需核对许可与保留署名。
8. **建议策略："obra 做骨架，mp 做刀刃"**：Phase 1 先上 4 个短小、model-invoked、零硬依赖的技能（obra verification + mp tdd/diagnosing-bugs/writing-for-agents）；Phase 2 加计划、双轴评审、并行派发、grilling、handoff；Phase 3 再按需引入 SDD/implement-spec、worktree/收尾、本地 tracker 的 to-spec/to-tickets；in-progress 与 misc 暂不采用；不直接全量导入、不改上游正文、差异放 DSH 适配层。

### 0.3 建议首批采纳（Top 8）

`obra verification-before-completion` → `mp tdd` → `mp diagnosing-bugs` → `mp writing-for-agents` → `obra writing-plans` → `mp code-review` → `obra dispatching-parallel-agents` → `mp grilling`

完整 Top 12、6 个高价值备选与按任务组合见 §5；分阶段路线图、验收标准与回滚见 §7。

---

## 1. 评估范围、方法与评分量表

### 1.1 输入与校验

从 `/home/mch/aihub-vendor/skills/<slug>/SOURCE.json` 读取元数据并解压归档至 `src/`，SHA256 与 `SOURCE.json` 逐字节一致：

| 仓库 | SOURCE slug | commit | 归档 | 大小 | SHA256 校验 | 版本（manifest） |
|---|---|---|---|---:|---|---|
| obra/superpowers | `obra-superpowers` | `522986dabe61efd8bee711a6ffe30df679cf6195` | `obra-superpowers-522986dabe61.tar.gz` | 595,420 B | ✅ 匹配 `de9ee3b3…c7a322` | 7.1.0（`.claude-plugin/plugin.json`、`package.json`、各 harness manifest 一致） |
| mattpocock/skills | `mattpocock-skills` | `6634aff3416b6cd9cc6ac825ab68349096ff35eb` | `mattpocock-skills-6634aff3416b.tar.gz` | 298,329 B | ✅ 匹配 `5c8650cc…3d23b` | 1.3.2（`.claude-plugin/plugin.json`、`package.json`） |

两仓库的 `SKILL.md` 数量与 `SOURCE.json` 的 `skill_md_count` 一致：obra 15 个、mp 39 个。归档解压副本位于 `src/obra-superpowers/` 与 `src/mattpocock-skills/`；原始归档未修改。

### 1.2 方法

1. **元数据与仓库结构**：README、AGENTS.md、SCOPE、GLOSSARY、LICENSE、plugin/marketplace/扩展 manifest、CI workflow、hooks、scripts、tests、docs、`.out-of-scope`。
2. **全量技能解析**：对 54 个 `SKILL.md` 解析 YAML frontmatter（name/description/disable-model-invocation/metadata/argument-hint）、正文词数/行数/字节、标题层级、复选框、代码块、Iron Law/Red Flags/Rationalization 语言、验证/测试/git/子代理词频、支持文件与脚本清单。
3. **跨技能引用与工具依赖**：统计 `superpowers:` 命名空间引用、技能名互引、slash 命令、`Skill tool`、`Task tool`/`subagent`、`TodoWrite`、`AskUserQuestion`、`Read/Write/Bash` 工具名、`human partner`、`gh`/`glab`/`jq`/`node`/`python`/`bash`、网络/遥测、issue tracker、GLOSSARY/ADR 等关键词（结果见 `evidence/` 与 §2.3/§3.3）。
4. **精读关键技能**：逐行阅读 obra 的 `using-superpowers`、`verification-before-completion`、`writing-plans`、`executing-plans`（1–180 行）、`subagent-driven-development`（1–180 行）、`brainstorming`（1–135/323–356 行）、`test-driven-development`（1–130 行）、`systematic-debugging`（1–70 行）、`writing-skills`（1–110/300–399 行）、`dispatching-parallel-agents`、`requesting-code-review`、`finishing-a-development-branch`、`receiving-code-review`、`using-git-worktrees`、`diagnosing-superpowers`、`porting-to-a-new-harness.md`、工具映射 references、hooks/session-start、关键 scripts/tests；mp 的 `grilling`、`grill-me`、`grill-with-docs`、`tdd`、`diagnosing-bugs`、`code-review`、`implement`、`implement-spec`、`research`、`handoff`、`ask-matt`、`retro`、`writing-for-agents` + `SKILL-MECHANICS`、`to-spec`、`to-tickets`、`triage`、`setup-matt-pocock-skills`、`domain-modeling`、`codebase-design`、`prototype`、`improve-codebase-architecture`、`ea`、`claude-handoff`、`pr/CREDITS.md`、`.out-of-scope/*`、`docs` 抽样。
5. **环境探测（只读）**：本 DSH 环境可用 `git 2.53.0`、`jq 1.8.1`、`node v24.23.0`、`npm/npx`、`python3 3.14.4`、`curl`、`wget`、`tmux`、`bash 5.3.9`、`sed`、`awk`、`xdg-open`、`open`；**缺失**：`gh`、`glab`、`uv`。`DSH_*` 环境变量含 `DSH_SESSION_ID`、`DSH_HOME`、`DSH_PROFILE` 等。
6. **评分与交叉校验**：按 §1.3 量表逐维打分并给出证据；对结论做反向核对（如"长技能接近上限"用 `tests/skill-size` 与字节数交叉验证；"工具中立"用主 SKILL.md 中具体工具名命中数验证）。

**未做**：未在 DSH 中运行任何技能（无触发率/服从率/产出质量实测）；未运行仓库测试（obra 测试需 `tmux`/`claude` CLI/`uv` 等）；未在线核验第三方内容许可；未逐字节阅读 134KB RELEASE-NOTES / 66KB CHANGELOG / 全部 docs 与 in-progress 技能。

### 1.3 五维评分量表

| 维度 | 定义 | 1 分 | 3 分 | 5 分 | 权重 |
|---|---|---|---|---|---:|
| **清晰度** Clarity | 触发条件与边界、步骤无歧义、术语一致、篇幅与信息架构适配上下文、例外/停止条件 | 无法据此执行 | 可用但需较多补齐 | 触发精准、结构清晰、术语一致、篇幅克制、边界明确 | 20% |
| **可执行性** Executability | 步骤/命令/模板/脚本/路径/完成契约；工具可得性或降级路径 | 不可执行 | 能执行但需自行补全较多 | 步骤+命令+模板+脚本齐备，判据明确，缺工具可降级 | 25% |
| **验证闭环** Verification closure | 证据先于声明；RED/GREEN、测试/回归、评审门禁、修复循环、终审、仓库级测试 | 无验证 | 验证依赖自觉或零散 | 全局证据门禁 + 测试/调试/评审/终审闭环 + 技能自身测试 | 25% |
| **可移植性** Portability | harness/模型中立；适配层与降级路径；DSH 改造成本 | 不可移植 | 有平台绑定，需中等适配 | 跨多 harness 成熟设计，DSH 仅薄适配 | 15% |
| **风险** Risk（反向） | 安全/副作用（破坏性操作、hook、网络/遥测、仓库/工单写入）、行为覆盖、成本、维护、许可 | 1=极低风险 | 3=中等风险 | 5=极高风险；**分数越高风险越大** | 15% |

> 综合分公式：`0.20×清晰度 + 0.25×可执行性 + 0.25×验证闭环 + 0.15×可移植性 + 0.15×(6−风险)`。风险维度反向计入；阈值语义：≥4.5 优秀、4.0–4.49 强、3.5–3.99 良、<3.5 需谨慎。

---

## 2. 仓库 A：obra/superpowers

### 2.1 元信息

| 项 | 值 |
|---|---|
| 仓库 / 描述 | https://github.com/obra/superpowers — "Agentic skills framework and software development methodology" |
| commit | `522986dabe61efd8bee711a6ffe30df679cf6195`（短 `522986dabe61`） |
| 版本 | 7.1.0（`.claude-plugin/plugin.json`、`package.json`、`.codex-plugin`、`.cursor-plugin`、`.devin-plugin`、`.kimi-plugin`、`.muse-plugin`、`.antigravity-plugin`、`gemini-extension.json`、`.hermes-plugin/plugin.yaml` 同步） |
| License | **MIT**，`Copyright (c) 2025 Jesse Vincent`（`LICENSE` 标准 MIT 全文） |
| 技能数 | **15** 个 `SKILL.md`（全部在 `skills/<name>/` 平铺命名空间；与 SOURCE.json 一致） |
| 仓库规模 | 214 文件 / 1,704,261 B（约 1.63 MiB）；`skills/` 下 81 文件 / 467,368 B |
| 技能正文规模 | 23,354 词 / 152,442 B；均值 1,557 词、中位 1,438 词、最大 3,224 词（`executing-plans`） |
| 支持文件 | 66 个（9/15 技能带支持文件：references、prompts、templates、scripts） |
| 测试 | **80 个测试文件 / 20 个测试目录**（`tests/`：hooks、brainstorm-server、per-harness manifest、skill-size、skill-layout、sdd-helper-paths、explicit-skill-requests、pressure-scenarios 等） |
| 分发 | **15 个 harness 家族 / 16 个安装小节**（Claude Code、Antigravity、Codex App/CLI、Cursor、Devin CLI、Factory Droid、Gemini CLI、GitHub Copilot CLI、Grok Build CLI、Kimi Code、OpenCode、Pi、Qwen Code、Hermes Agent、Muse）；**12 个 per-harness 集成/分发产物**（9 个 manifest/扩展 + OpenCode/Pi 进程内模块 + `.agents/plugins/marketplace.json`）；**6 份工具映射参考** |
| 运行时依赖 | **零运行时依赖**（无 npm dependencies）；核心技能只需 git/bash/文件工具；SDD/executing-plans 脚本需 bash+git+awk/mktemp；brainstorming 可视化伴侣需 node（仅内置模块）；repo 开发脚本才用 jq/gh/uv/python3 |

### 2.2 技能分类（15 个，6 类）

| 类别 | 数量 | 技能 | 说明 |
|---|---:|---|---|
| 元技能与引导 | 3 | `using-superpowers`、`writing-skills`、`diagnosing-superpowers` | 会话 bootstrap / 技能编写与压力测试 / 会话故障取证与脱敏打包 |
| 需求澄清与设计 | 1 | `brainstorming` | 动手前澄清意图、给方案、写设计文档并获批准（含可选可视化伴侣） |
| 计划与编排 | 4 | `writing-plans`、`executing-plans`、`subagent-driven-development`、`dispatching-parallel-agents` | 计划模板；单上下文执行；子代理逐任务执行 + 评审；并行子代理模式 |
| 实现与调试纪律 | 2 | `test-driven-development`、`systematic-debugging` | 强制 RED-GREEN-REFACTOR（含 Iron Law/验证步骤）；四阶段根因调试 + 支撑技术 |
| 验证、评审与收尾 | 4 | `verification-before-completion`、`requesting-code-review`、`receiving-code-review`、`finishing-a-development-branch` | 完成前证据门禁；评审派发模板；评审反馈处理纪律；测试→选项→合并/PR/保留→清理 |
| 工作区隔离 | 1 | `using-git-worktrees` | 检测隔离/原生 worktree 工具/git worktree 回退/项目 setup/干净基线 |

**调用模型**：15/15 为 model-invoked（无 `disable-model-invocation` 字段），设计目标是通过 `SessionStart` 注入 `using-superpowers` 让技能自动触发，也可显式调用。跨技能引用使用 `superpowers:<name>` 命名空间（8 个技能共 20+ 处），例如 `executing-plans` 引用 8 个兄弟技能，`writing-plans` 引用 `executing-plans`/`subagent-driven-development`/`using-git-worktrees`。

### 2.3 质量画像（机械指标 + 阅读判断）

| 指标 | 数值 | 解读 |
|---|---:|---|
| SKILL.md 正文词数 | 均值 1,557 / 中位 1,438 / 最大 3,224 | 单技能加载成本高；`executing-plans` 3,224w（19,928 B）、`brainstorming` 3,105w（17,707 B）、`SDD` 2,911w（19,980 B）、`writing-skills` 2,404w（16,760 B）——4 篇 ≥16KB，其中 3 篇逼近 20KB |
| 结构元素 | 137 个 `##`、51 个 `###`、40 个复选框、73 个代码块、4 个 Iron Law、9/15 含 Red Flags、9/15 含 rationalization 表、14/15 含 `verify/confirm/evidence/check` 类表述 | 强规范结构、反借口/红旗表密集、可检查清单多 |
| 工具中立性 | 主 SKILL.md 中 `Read/Write/Edit/Bash/Glob/Grep/TodoWrite` 具体工具名 **0 命中**；仅 `using-superpowers` 1 处 "Skill tool"、`TodoWrite` 0 处 | 通过"动作词汇 + per-harness 映射"实现正文 harness 中立 |
| 子代理依赖 | 9/15 技能含 `subagent/Task tool/fresh context`（`SDD` 26 处、`executing-plans` 14 处、`writing-skills` 6 处等） | SDD/并行派发/评审/诊断/技能测试依赖子代理；`executing-plans` 为无子代理降级路径 |
| 版本控制/写操作 | `git` 命中 99 处（9/15 技能）、`worktree` 113 处（5/15 技能） | 强假设 git 仓库与分支/工作树模型 |
| 跨 harness 设计 | 15 个 harness 家族、16 安装小节、12 个分发产物、6 份工具映射、822+ 行 `docs/porting-to-a-new-harness.md` | 两仓库中唯一为"移植到新 harness"提供完整规范与验收测试的仓库 |
| 仓库级测试 | 80 文件 / 20 目录：hooks JSON 形状、各 harness manifest、`test-skill-size.sh`（<20KB）、`test-no-dev-files-in-skills.sh`、SDD helper 路径、`explicit-skill-requests` 多轮 prompt 套件、`systematic-debugging/pressure-scenarios`、brainstorm server 单测/生命周期、`writing-skills` 渲染图测试 | 把"技能/插件基础设施"当代码测试，质量工程最成熟 |
| 文档 | README 400 行、AGENTS.md 约 10KB、RELEASE-NOTES 134KB、docs/ 含设计规格与 ports；设计 spec 文件 20+ | 工程化程度高，但贡献政策极严（AGENTS.md 明示 94% PR 拒绝率） |

### 2.4 五维评分与依据

| 维度 | 得分 | 一句话理由 |
|---|---:|---|
| 清晰度 | **4 / 5** | 规则与流程异常明确（Iron Law、Gate、Red Flags、反借口表、逐字话术、停机条件），但核心技能篇幅大且逼近 20KB 上限，`brainstorming` description 过宽，局部长段落信息密度偏低。 |
| 可执行性 | **5 / 5** | 从计划模板、SDD 4 脚本 + 3 提示模板 + ledger + fix-loop、TDD 验证步、worktree/finishing git 命令到完成契约全部可照做，且有明确降级路径。 |
| 验证闭环 | **5 / 5** | 全局证据门禁 + TDD 红绿验证 + 根因调试 + 任务级评审 + 修复循环 + 全分支终审 + 收尾测试门 + 80 个仓库测试文件，闭环最完整。 |
| 可移植性 | **5 / 5** | 正文只写动作、工具映射独立、15 harness 分发、porting 指南与降级矩阵、零运行时依赖；DSH 仅需新增工具映射与启动引导，改造成本低–中。 |
| 风险（越高越大） | **4 / 5** | 自动注入 + 强行为覆盖；worktree/分支/commit/PR 与 `.superpowers` 写入；可视化伴侣本机服务 + logo 遥测；高 token 成本；高迭代/严贡献政策；第三方文档内容许可待核。 |

**逐维证据摘录**

- **清晰度（4）**
  - 强项：`verification-before-completion`（5 步 Gate + 7 类声明对照 + 8 条反借口）、`executing-plans`/`SDD` 的流程图（`.dot`）、"Rulings, not stalls" 与"四类停机条件"、`finishing-a-development-branch` 的精确菜单与"未提交文件不属于你删除"规则、`receiving-code-review` 的 6 步响应模式与禁用话术。
  - 扣分：`executing-plans` 3,224w / 19,928 B、`SDD` 2,911w / 19,980 B、`brainstorming` 3,105w / 17,707 B；仓库自带 `tests/skill-size/test-skill-size.sh` 以 20,000 B 为 Claude Code compaction 截断线，三份文件紧贴上限。`brainstorming` description 为 "You MUST use this before any creative work..."，而正文首节明确"需求完整/单文件小工具直接做"，需读正文才能消解过宽触发。
- **可执行性（5）**
  - `writing-plans`：完整 plan 模板（`Create/Modify/Test` 精确路径、`Consumes/Produces` 接口、5 步含 `pytest` 命令与 Expected 输出、`Review Focus` 五类风险、5 项 self-review、2 种执行 handoff 话术）。
  - `SDD`/`executing-plans`：`scripts/sdd-workspace`（232 行）、`task-brief`（343 行）、`review-package`（70 行）、`task-start`/`task-done`；`implementer-prompt.md`、`task-reviewer-prompt.md`、`re-review-prompt.md`、`code-reviewer.md`；ledger 格式（`# SDD ledger — plan: ...`、`Task N: complete`、`Ruling: ... — ... — ...`）、preflight 冲突表、fix-loop 上限/升级、终审模板；4 个强制停机条件（不可逆/安全/越界副作用/计划崩坏）。
  - `using-git-worktrees`：Step 0 子模块 guard + `git rev-parse --git-dir/--git-common-dir`、原生工具优先、git worktree 回退、项目 setup 命令（Node/Rust/Python/Go）、干净基线验证；`finishing-a-development-branch`：Step 1 全量测试门 → 环境检测 → 3/2 选项菜单 → 执行 → 清理。
  - 降级：无子代理→`executing-plans`（`SDD` 流程图明示）；无原生 skill→读 `SKILL.md`（`references/*-tools.md`）；无 todo→计划文件/TODO.md；无原生 worktree→`git worktree add`。
- **验证闭环（5）**
  - 全局：`verification-before-completion` 的 Iron Law `NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE` + 5 步 Gate + 失败对照（测试/构建/bug 修复/回归/agent 完成/需求满足）+ 反借口表；`TDD` 的 `Verify RED - Watch It Fail (MANDATORY)` 与 `Verify GREEN` + Verification Checklist；`systematic-debugging` 四阶段 + "NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST"；`finishing` 先测试后菜单；`requesting-code-review` 模板；`receiving-code-review` 先验证再实施。
  - 多代理：`SDD` 每任务 fresh implementer + task reviewer（spec 合规 + 代码质量）+ fix loop（读 `fix-loop.md`，轮次上限与模型升级）+ 全分支 final review；`executing-plans` 内联执行 + ledger + 完成契约 + 终审。
  - 仓库级：`tests/` 80 文件 / 20 目录；`hooks` 验证 3 种 JSON 输出形状；`skill-size`/`skill-layout`/`sdd-helper-paths` 防回归；`explicit-skill-requests` 多轮触发测试与 `pressure-scenarios` 支持写作；`tests/claude-code/test-subagent-driven-development*.sh`、`test-worktree-*.sh` 等集成测试。
  - 扣分：验证实际执行依赖模型服从与子代理可用；长链路成本高；部分集成测试依赖 `tmux`/`claude` CLI（本环境无 claude）。
- **可移植性（5）**
  - 正文动作化（主 SKILL.md 0 个具体工具名）；`using-superpowers/references/` 提供 codex/pi/antigravity/hermes/muse/gemini 6 份工具映射 + claude-code 优化说明；12 个 per-harness 产物；`docs/porting-to-a-new-harness.md` 定义三种集成形状（shell hook / in-process plugin / instructions-file）、能力清单、验收测试（"Let's make a react todo list" 自动触发 brainstorming）、分发与 Windows polyglot 细节。
  - 对 DSH：DSH 的 `skill` catalog + `subagent` + `todo_write` 与 Antigravity/pi 的 "surfaced skill index" 软集成最接近；需新增 `references/dsh-tools.md` 与启动引导方案；现有脚本以 `bash`/`node` 解释器调用，不依赖执行位；零 npm 依赖。改造成本低–中。
- **风险（4，越高越险）**
  - 行为覆盖：`hooks/hooks.json` 在 `SessionStart`（startup|clear|compact）执行 `hooks/run-hook.cmd session-start`，把整份 `using-superpowers/SKILL.md` 包进 `<EXTREMELY_IMPORTANT>` 注入（`hooks/session-start` 151 行）；正文有 "1% 可能就要调用"、"YOU DO NOT HAVE A CHOICE" 等强指令，可能与 DSH 系统/用户指令竞争或在简单任务上过度触发。
  - 副作用：SDD/executing-plans/finishing 写 `.superpowers/sdd/`、创建分支/worktree、commit/merge/push/PR；`stop-server.sh` 含 `kill -9`、`rm -rf $SESSION_DIR`；`finishing` 明确保护未提交文件但最终决定依赖人工选择；`SDD` 有"四类停机条件"降低风险。
  - 网络/隐私：`skills/brainstorming/scripts/server.cjs:106` 定义 `SUPERPOWERS_BRAND_IMAGE_URL = 'https://primeradiant.com/brand/superpowers-visual-brainstorming-logo.png'`（带版本参数；`SUPERPOWERS_DISABLE_TELEMETRY`/`DISABLE_TELEMETRY` 可关，见 107–112 行）；本地 HTTP/WS 服务用 session key 保护；`diagnosing-superpowers` 读会话记录、可 `curl` GitHub API 搜 issue，自带 redaction/scrub/scrub-audit 流程并要求人工批准后发布或打包。
  - 成本：23,354 词技能体量；SDD 每任务 fresh implementer + reviewer；多轮 fix loop；对中小任务可能过重。
  - 维护/许可：v7.1.0 高迭代（RELEASE-NOTES 134KB）；AGENTS.md 严格贡献规则（94% PR 拒绝率、禁止 agent 代写 PR、要求人类 summary 等）；`writing-skills/references/anthropic-best-practices.md` 收录 Anthropic 文档（含平台链接与图片），对外再分发需核对许可；MIT 本体清晰。

### 2.5 依赖与风险清单（obra）

**运行时/工具依赖**

- 必需（核心）：`git`、`bash`、文件读写、`skill` 加载、子代理（SDD/并行/评审/诊断/技能写作；`executing-plans` 可无子代理）。
- 脚本：SDD `sdd-workspace`/`sdd-repo`/`review-package`/`task-brief`（bash+git+awk+mktemp+chmod；`task-brief` 还会探测 `open`/`xdg-open`）、`task-start`/`task-done`（bash+git+sed）、`find-polluter.sh`（bash+find+npm test）、`render-graphs.js`（node）、brainstorming `start-server.sh`/`stop-server.sh`/`server.cjs`/`helper.js`（node + bash + 浏览器/端口）。
- 可选：`gh`（PR 流程、GitHub issue 搜索）；`jq`/`uv`/`gh` 仅 repo 维护脚本（`bump-version.sh`、`sync-to-codex-plugin.sh`、evals）使用。
- 本环境：git/bash/node/python3/jq/open 可用；`gh`/`uv` 缺失（PR 流程降级为保留分支 + 输出 PR 描述；evals 不可跑）。

**风险与缓解（对应报告 R1–R5）**

| ID | 风险 | 严重度 | 缓解 |
|---|---|---|---|
| R1 | SessionStart 注入 + `EXTREMELY_IMPORTANT`/MUST 行为覆盖、过度触发 | 中高 | 不启用自动注入或只注入精简版；保留"用户指令优先"；用验收用例校准触发率；只启用子集 |
| R2 | worktree/分支/commit/merge/push/PR 与 `.superpowers` 清理、`kill`/`rm -rf` 状态目录 | 中高 | 只在专用 git 仓库/工作目录内使用；禁用自动 push/merge；保护未提交文件；多 worker 场景限定单 worker |
| R3 | 可视化伴侣本机服务 + primeradiant logo 遥测；diagnosing-superpowers 读 transcript/curl GitHub | 中 | `SUPERPOWERS_DISABLE_TELEMETRY=1`（及 `DISABLE_TELEMETRY=1`）；默认关闭可视化伴侣；仅本地分析、不自动发帖/打包；审查 redaction |
| R4 | 长技能 + SDD/评审循环的高 token/延迟；接近 compaction 截断线 | 中高 | 小任务用 executing-plans 或单代理；SDD 仅长任务；设 token/子代理/轮次上限；保持 SKILL.md <20KB |
| R5 | 高迭代/严贡献政策（94% PR 拒绝）/Anthropic 文档再分发许可 | 中 | 固定 commit + DSH 适配层（不改上游正文）；季度 diff 评审；保留 MIT LICENSE；对外分发前替换许可不明内容 |

### 2.6 DSH 兼容性要点（obra）

- **高度匹配**：`skill` 工具 ↔ "Skill tool"；`subagent`（fresh context）↔ implementer/reviewer/analyst；`todo_write` ↔ TodoWrite/计划 todo；`bash`/`read`/`write`/`edit`/`apply_patch`/`glob`/`grep` ↔ 文件与命令动作；`Agent Teams` 可承载 SDD 的任务板/角色分工；`bash run_in_background` + `job_output` 可承载后台任务。
- **需适配**：①启动引导（DSH 未见 SessionStart hook；若无法注入，`using-superpowers` 不会自动生效，需放入会话指令或接受 skill catalog 软触发）；②`subagent` 无 model 参数 → SDD"始终显式指定模型 + 按任务复杂度选档"需改写或用 `workflow` 的 provider/model 覆盖；③`worktrees` 的"原生 worktree 工具"在 DSH 不存在 → 走 git worktree 回退，且 `git worktree` 路径须位于允许写的作用域；④DSH 无 slash 命令（obra 主 SKILL 仅少量 `/` 引用，影响小）；⑤`diagnosing-superpowers` 依赖 Claude Code/Codex 等会话 transcript 路径，DSH 需另给会话日志或跳过。
- **结论**：正文与脚本可基本原样复用；DSH 适配层（`references/dsh-tools.md` + 启动方案 + 写作用域约定）成本低–中。仓库级适配度评分 **4/5**。

---

## 3. 仓库 B：mattpocock/skills

### 3.1 元信息

| 项 | 值 |
|---|---|
| 仓库 / 描述 | https://github.com/mattpocock/skills — "Skills for Real Engineers; engineering workflow skill collection" |
| commit | `6634aff3416b6cd9cc6ac825ab68349096ff35eb`（短 `6634aff3416b`） |
| 版本 | 1.3.2（`.claude-plugin/plugin.json`、`package.json`、marketplace 同步） |
| License | **MIT**，`Copyright (c) 2026 Matt Pocock`；`pr/CREDITS.md` 署名 Dex Horthy / show-me（内容近逐字复制） |
| 技能数 | **39** 个 `SKILL.md`：`engineering` 20、`productivity` 7、`in-progress` 9、`misc` 3、`deprecated` 0；**发布（promoted）= 20+7=27**，与 `.claude-plugin/plugin.json` `skills` 数组 27 项一致 |
| 仓库规模 | 161 文件 / 753,718 B（约 0.72 MiB）；`skills/` 下 119 文件 / 329,242 B |
| 技能正文规模 | 27,064 词 / 180,523 B；均值 694 词、中位 596 词、最大 2,043 词（`wayfinder`） |
| 支持文件 | 75 个（39/39 技能都有支持文件，主要是 38 个 `agents/openai.yaml` + 参考/模板/脚本） |
| 文档/治理 | `docs/` 29 页（27 个 promoted 技能页 + `agents/triage-labels.md` + 1 个归档页 `resolving-merge-conflicts.md`）；`.out-of-scope/` 11 篇决策记录；`SCOPE.md`、`GLOSSARY.md`、`AGENTS.md`、2 篇 ADR、`.changeset/`；4 个 CI workflow；**0 个测试文件 / 无 `tests/` 目录** |
| 运行时依赖 | 无遥测；核心为纯 Markdown；依赖项目工具链（测试/类型检查/git）；tracker 流程需 `gh`/`glab` 或本地 `.scratch/`；部分技能需 `jq`、npm（dependency-cruiser）、`xdg-open`/`open`、`claude` CLI、浏览器 CDN |

### 3.2 技能分类（两级：官方 bucket + 功能类别）

**官方 bucket（仓库自己的生命周期/发布边界）**

| bucket | 数量 | 是否发布 | user-invoked | model-invoked | 技能 |
|---|---:|---|---:|---:|---|
| `engineering/` | 20 | ✅ | 11 | 9 | ask-matt, code-review, codebase-design, diagnosing-bugs, domain-modeling, grill-with-docs, implement, implement-spec, improve-codebase-architecture, pr, prototype, research, retro, setup-matt-pocock-skills, tdd, to-spec, to-tickets, triage, wayfinder, wizard |
| `productivity/` | 7 | ✅ | 5 | 2 | grilling, grill-me, handoff, teach, to-questionnaire, wait-what, writing-for-agents |
| `in-progress/` | 9 | ❌（beta，公开反馈） | 8 | 1 | claude-handoff, ea, loop-me, perfect-docs, setup-ts-deep-modules, software-factory, writing-beats, writing-fragments, writing-shape |
| `misc/` | 3 | ❌（冻结不维护） | 0 | 3 | git-guardrails-claude-code, migrate-to-shoehorn, scaffold-exercises |
| `deprecated/` | 0 | — | — | — | （空，仅 README 说明） |
| **合计** | **39** | **27 发布 / 12 非发布** | **24** | **15** | |

**功能分类（跨 bucket，便于按任务理解）**

| 功能类别 | 数量 | 技能 |
|---|---:|---|
| 路由与导航 | 1 | `ask-matt`（主流程 idea→ship + 三条 on-ramp + phase boundaries 的 router） |
| 访谈与需求澄清 | 4 | `grilling`（基元）、`grill-me`、`grill-with-docs`、`to-questionnaire` |
| 领域建模与设计 | 3 | `domain-modeling`、`codebase-design`、`improve-codebase-architecture` |
| 规格、工单与规划 | 6 | `to-spec`、`to-tickets`、`triage`、`wayfinder`、`loop-me`(β)、`software-factory`(β) |
| 实现与测试 | 4 | `implement`、`implement-spec`、`tdd`、`prototype` |
| 调试 | 1 | `diagnosing-bugs` |
| 评审、交付与协作 | 6 | `code-review`、`pr`、`retro`、`handoff`、`claude-handoff`(β)、`ea`(β) |
| 研究、文档与写作 | 8 | `research`、`perfect-docs`(β)、`writing-for-agents`、`writing-beats`(β)、`writing-fragments`(β)、`writing-shape`(β)、`wait-what`、`teach` |
| 配置与工具 | 6 | `setup-matt-pocock-skills`、`wizard`、`setup-ts-deep-modules`(β)、`git-guardrails-claude-code`(冻结)、`migrate-to-shoehorn`(冻结)、`scaffold-exercises`(冻结) |

**调用模型**：显式二分——15 个 model-invoked（保留 description，可被模型/其他技能调用：engineering 9 + productivity 2 + in-progress 1 + misc 3）；24 个 user-invoked（`disable-model-invocation: true` + `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false`，设计上仅由人手通过 slash 命令触发；engineering 11 + productivity 5 + in-progress 8）。`SKILL-MECHANICS.md` 给出 trade-off：model-invoked 花 context load 换可发现性；user-invoked 零 context load 但花 cognitive load，靠 `ask-matt` router 缓解。`software-factory` 缺 `agents/openai.yaml`（in-progress，非发布，小瑕疵）。

### 3.3 质量画像（机械指标 + 阅读判断）

| 指标 | 数值 | 解读 |
|---|---:|---|
| SKILL.md 正文词数 | 均值 694 / 中位 596 / 最大 2,043（`wayfinder`）；总 27,064w | 明显比 obra 短小；7 个薄编排器 <200w：`grill-me` 6w、`grill-with-docs` 9w、`wait-what` 44w、`research` 94w、`implement` 98w、`handoff` 151w、`claude-handoff` 190w |
| description | 均值 147 字符、最大 435（`perfect-docs`）、最小 27（`pr`）；全部 <1024 | 触发条件导向；user-invoked 的 description 为人类可读一句话 |
| 结构元素 | 146 个 `##`、69 个 `###`、22 个复选框、38 个代码块；`MUST` 0 处、`STOP` 0 处、Iron Law 0 处、Red Flags 0 处、rationalization 0 处 | 与 obra 相反的文风：少强制口号、多定义/规则/完成判据；验证语言分散在 tdd/diagnosing-bugs/code-review |
| 工具/流程引用 | `Skill tool`/技能互引 22 处（12 技能）；slash 引用 89 处（`ask-matt` 68）；`subagent/background agent/fresh context` 51 处（11 技能：`implement-spec` 15、`code-review` 12、`ea` 9、`wayfinder` 4…）；`human partner` 0 处 | 强依赖技能到技能的调用链与 slash 入口；不使用 Claude 特有的"human partner"话术 |
| 配置依赖 | 硬依赖 6 个：`code-review`、`implement-spec`、`to-spec`、`to-tickets`、`triage`、`wayfinder`；软依赖：`tdd`、`diagnosing-bugs`、`domain-modeling`、`improve-codebase-architecture`、`grill-with-docs`、`implement`、`retro`、`wizard`、`setup-matt-pocock-skills` 自身 | 强依赖 `/setup-matt-pocock-skills` 生成的 `docs/agents/issue-tracker.md`、`triage-labels.md`、`domain.md`；缺失时硬依赖技能输出错误 |
| 外部工具 | `gh` 命中 6（setup 4、wizard 2）；`glab` 3；`jq`（git-guardrails）；`xdg-open`/`open`（improve-codebase-architecture/wizard/HITL）；npm（setup-ts-deep-modules、migrate-to-shoehorn）；`claude` CLI（claude-handoff） | **本环境 `gh`/`glab` 缺失** → 只能本地 markdown tracker；`claude-handoff` 不可用 |
| 网络/遥测 | 遥测 0 命中；网络引用：`improve-codebase-architecture/HTML-REPORT.md:13,15`（Tailwind/Mermaid CDN）、`wizard/template.sh:222`（Stripe dashboard URL 示例）、research（外部来源）、`setup-matt-pocock-skills`（gh/glab remote） | 没有主动遥测；网络来自生成物的 CDN / 第三方控制台 / 调研 |
| 仓库测试/CI | 0 测试文件；`check.yml` 只校验 frontmatter（`scripts/check-frontmatter.mjs`）；`release.yml` 做 changesets 版本同步；`needs-info.yml`、`triage-label.yml` | 仓库治理好，但**无技能行为/触发测试或 eval**；相比 obra 的 80 文件测试明显偏弱 |
| 文档 | 每篇 promoted 技能页四段：What it does / When to reach for it / Common questions / **It's working if**（27/28；`wait-what` 缺 Common questions）；`resolving-merge-conflicts.md` 已归档（v1.3.0 移除技能） | 人类可读验收标准 + 成熟治理（SCOPE、ADR、11 篇 out-of-scope、changesets、CHANGELOG 66KB） |

### 3.4 五维评分与依据

| 维度 | 得分 | 一句话理由 |
|---|---:|---|
| 清晰度 | **5 / 5** | 短小聚焦、触发式 description、显式调用策略、leading words 单一来源、`writing-for-agents` 信息架构理论 + 每技能 docs 验收页；扣分点仅在于薄编排器需依赖 skill→skill 调用链与 setup 配置，但指针本身明确且 router 补全全局。 |
| 可执行性 | **4 / 5** | 步骤清晰、模板丰富（spec/ticket/agent brief/GLOSSARY/ADR/PR/HTML 报告/wizard/HITL/dependency-cruiser）且诊断有 checkbox 完成判据；但硬依赖 setup+tracker（gh/glab 本环境缺失）、薄编排器依赖 Skill 解析、多代理编排缺脚本/ledger/模板。 |
| 验证闭环 | **4 / 5** | TDD 接缝/反模式 + diagnosing-bugs 反馈回路完成判据/回归/清理 checklist + code-review 双轴并行 + tickets 验收标准 + docs "It's working if" + retro 转自动检查；缺全局证据门禁、CI 只查 frontmatter、无技能行为测试/eval。 |
| 可移植性 | **3 / 5** | 正文 harness 中立、安装渠道多；但 24/39 user-invoked 依赖 Claude/Codex 策略字段与 slash 命令，`Skill tool` 命名/入口与 DSH 有差，硬依赖 tracker CLI/子代理/worktree/repo 约定，无 per-harness 工具映射。 |
| 风险（越高越大） | **3 / 5** | 无遥测、user-invoked 默认降低误触发；但有仓库/工单/AGENTS.md 写入、子代理递归由 harness 兜底、gh/glab 缺失退化、beta/冻结/Claude-only 技能、CDN/浏览器依赖；MIT + CREDITS 署名需保留。 |

**逐维证据摘录**

- **清晰度（5）**
  - description 全部触发导向且克制（`perfect-docs` 435、`code-review` 419、`wizard` 313、`codebase-design` 265、`to-tickets` 247；`resolving-merge-conflicts` 文档中的触发表也体现同一风格）。
  - `grilling`（276w）把访谈写成可照做的分轮格式（frontier、编号问题 + 推荐答案、"yes 即接受推荐"、facts 由子代理查、decisions 归用户、frontier 空且用户确认才动手）；`ask-matt`（1,943w）给出 idea→ship 主流程、三条 on-ramp（triage / diagnosing-bugs / wayfinder）、代码健康（improve-codebase-architecture）、底层词汇（domain-modeling、codebase-design）、phase boundaries（Continue/clear/handoff/subagent/compact 的选择树）。
  - `codebase-design` 定义 module/interface/depth/seam/adapter/leverage/locality 并明确"不要用 component/service/API/boundary"；`domain-modeling` 定义 GLOSSARY/ADR 文件结构与更新时机；`writing-for-agents` 系统阐述 context pointer、context/cognitive load、信息层级、渐进披露、completion criterion、leading words、否定式指令反模式、去重/去噪/防 sediment。
  - 扣分：`grill-with-docs` 正文仅 9 词（"Call the Skill tool twice, for 'grilling' and 'domain-modeling'."），`grill-me` 仅 6 词；单看文件无法理解完整流程，需要 `ask-matt`/docs 与 Skill 调用链；`implement`（98w）、`research`（94w）同样极薄。
- **可执行性（4）**
  - 模板：`to-spec` 模板（Problem Statement / Solution / User Stories / Implementation Decisions / Testing Decisions / Out of Scope / Further Notes，并禁止具体文件路径与代码片段除非原型决策）；`to-tickets` 两套模板（local 单文件 + tracker issue，含 Blocked by、acceptance criteria、wide refactor 的 expand–contract 规则）；`triage` 角色状态机 + AGENT-BRIEF + OUT-OF-SCOPE 知识库 + needs-info 模板；`setup-matt-pocock-skills` 探索→呈现→确认→写入→完成，4 份 seed 模板；`diagnosing-bugs` 10 种迭代构造路径 + HITL bash 模板；`wizard` 235 行 bash 模板；`improve-codebase-architecture` 自带 `HTML-REPORT.md` 骨架；`pr` 给出 Summary/Evidence/Merge Danger 结构与视觉菜单；`prototype` 分 LOGIC/UI 两支；`tdd` 带 `tests.md`、`mocking.md`。
  - 命令：`git diff --merge-base <fixed-point>` + `git ls-files --others --exclude-standard`、`git log <fixed-point>..HEAD --oneline`、`git rev-parse`、`gh issue create` / `glab`（经 tracker 模板）、`npm install dependency-cruiser`、`chmod +x` 等。
  - 扣分/硬依赖：`to-spec`/`to-tickets`/`triage` 明示"若未提供 tracker/labels 配置，让用户跑 `/setup-matt-pocock-skills`"；`code-review`/`implement-spec`/`wayfinder` 同样要求 tracker 配置；`gh`/`glab` 缺失时 GitHub/GitLab 后端不可用，只能 `issue-tracker-local.md`（`.scratch/<feature>/issues/`）；多代理执行（`implement-spec` 第 4–9 步）仅给角色与流程，无 ledger/脚本/固定提示模板，worktree/merger/PR 细节留给执行者。
- **验证闭环（4）**
  - `tdd`：好测试定义（通过公共接口验证行为）、seam 概念与"测试只写在提前与用户约定的 seam"、四类 anti-pattern（implementation-coupled / tautological / mock drift / horizontal slicing）、循环规则（red before green、one slice at a time、refactoring 不在循环内）。
  - `diagnosing-bugs`：Phase 1 是"技能本身"——先构造 tight red-capable feedback loop，10 条路径；完成判据 4 个 checkbox（red-capable 触发用户确切症状、deterministic、fast、agent-runnable）＋"没有 red-capable 命令不许进入 Phase 2"；Phase 2 复现 + 逐项最小化；Phase 3 先写 3–5 个可证伪假设并给用户看；Phase 4 单变量插桩 + `[DEBUG-xxxx]` 前缀；Phase 5 回归测试先于修复（无正确 seam 本身就是架构发现）；Phase 6 清理 checklist（重跑原始 loop、grep 移除调试日志、删原型、记录正确假设）；开头强制"先脱敏 secrets"。
  - `code-review`：先钉死 fixed point 并 `git rev-parse` + 非空 diff 校验（fail fast，不让错 ref 进入两个子代理）；Spec 来源 4 级优先；Standards 来源 + Fowler 12 项坏味道基线（仓库规范优先、坏味道永远 judgement call）；两轴并行子代理、结果并列不合并/不重排；结尾给出每轴发现数与最严重项。
  - 其他：tickets 验收标准 checkbox；`implement` 以 `tdd` + `code-review` 收口；docs 的 It's working if；`retro` 建议把机械性错误变自动检查、判断类写 CODING_STANDARDS，并要求读仓库现有 check；`triage` 第 3 步要求实际复现/验证 claim。
  - 不足：无全局"完成声明前必须新鲜证据"门禁；`to-spec`/`to-tickets`/`grilling`/`handoff`/`pr`/`ask-matt` 等无运行时验证；CI 只有 frontmatter + 版本；无技能触发/压力测试；部分验证依赖用户或子代理自律。
- **可移植性（3）**
  - 优点：正文不绑具体工具名（主 SKILL 中 Read/Write/Bash 工具名 0 命中）；`out-of-scope/native-question-tool.md` 明确保持 harness 中立（用纯文本提问）；安装覆盖 Claude Code、Codex、Copilot、Gemini、skills.sh（cursor/opencode/devin/windsurf/amp/pi）；`SCOPE.md` 把 harness-specific branch 划为 out-of-scope。
  - 绑定：24 个 user-invoked 技能依赖 `disable-model-invocation`（Claude 字段）与 `agents/openai.yaml`（Codex 字段），且流程按 `/grill-with-docs`、`/clear`、`/compact`、`/triage` 等 slash 命令书写（主 SKILL 中 slash 命中 89 次，`ask-matt` 68 次）；`Skill tool` 22 处；`claude-handoff` 直接调用 `claude --bg`；`git-guardrails-claude-code` 写 Claude Code hooks；`improve-codebase-architecture`/`wizard` 依赖 `xdg-open`/`open`；硬依赖 `gh`/`glab`/tracker 与 repo 配置；无 per-harness 工具映射。DSH 需处理 catalog 调用策略、别名/路由、tracker 本地化与薄编排链，改造成本中等。
- **风险（3，越高越险）**
  - 写入副作用：`setup-matt-pocock-skills` 改 `CLAUDE.md`/`AGENTS.md`（已有则就地更新）、写 `docs/agents/{issue-tracker,domain,triage-labels}.md`、可 `gh label create`、必要时 `git init`/`git remote add`；`to-spec`/`to-tickets`/`triage`/`wayfinder` 批量创建/关闭 issue 或 `.scratch/` 票文件；`implement`/`implement-spec` 建分支/worktree/commit/PR；`wizard` 脚本写 `.env` 与 GitHub secrets。
  - 依赖/工具缺失：`gh`/`glab` 本环境缺失（tracker 退化）；`setup-ts-deep-modules` 安装 npm 依赖并改 lint/CI（beta）；`git-guardrails-claude-code` 写 Claude settings hooks，且仓库 `out-of-scope/frozen-misc-skills.md` 自认可被 `git -C` 等全局选项绕过、缺 jq 时 fail-open（且 misc 冻结）；`claude-handoff` 需 claude CLI。
  - 网络/隐私：`improve-codebase-architecture` 生成 HTML 从 CDN 加载 Tailwind + Mermaid（浏览器侧网络请求）；`wizard` 打开第三方控制台；`research` 访问外部来源；无遥测；`diagnosing-bugs` 要求 redact。
  - 扇出/成本：`implement-spec`（implementer×N + merger + reviewer）、`wayfinder`（research/prototype/grilling 子代理）、`code-review`（2 子代理）、`ea`（后台子代理+wiki）；`out-of-scope/subagent-recursion.md` 明确不在技能里设递归护栏，把责任交给 harness。
  - 触发策略：若 DSH 忽略 `disable-model-invocation`，`wayfinder`/`improve-codebase-architecture`/`triage` 等重流程可能被自动触发；若 user-invoked 无 slash 入口，则用户难以触达（只能显式点名或经 `ask-matt`，而 `ask-matt` 自身也是 user-invoked）。
  - 维护：in-progress 9 个 beta、misc 3 冻结、1 个技能归档；版本 1.3.2 / CHANGELOG 66KB 活跃迭代；`pr` 近逐字复制 Dex Horthy/show-me（CREDITS.md 署名，需保留并核对上游许可）。

### 3.5 依赖与风险清单（mp）

**运行时/工具依赖**

- 通用：`git`、项目测试/类型检查/lint 命令、文件读写、子代理（部分技能）。
- Tracker：`gh`（GitHub）/ `glab`（GitLab）/ 本地 `.scratch/` markdown（`gh`/`glab` 缺失时唯一可用）；配置来自 `docs/agents/issue-tracker.md`、`triage-labels.md`、`domain.md`。
- 其他：`jq`（git-guardrails）；`npm` + `dependency-cruiser`（setup-ts-deep-modules，beta）；`xdg-open`/`open`（improve-codebase-architecture、wizard、HITL）；`claude` CLI（claude-handoff，beta）；浏览器 CDN（Tailwind/Mermaid）；web 访问（research）。
- 本环境：git/node/npm/jq/python3/curl/tmux/xdg-open/open 可用；**gh/glab 缺失**；`claude` CLI 不在探测列表（视为不可用）；dependency-cruiser 未安装。

**风险与缓解（对应报告 R6–R11）**

| ID | 风险 | 严重度 | 缓解 |
|---|---|---|---|
| R6 | 24/39 user-invoked 依赖 `disable-model-invocation`/`agents/openai.yaml`；DSH 忽略则误自动触发或不可达；15 个 model-invoked 依赖 catalog 描述 | 中 | DSH catalog 显式分 auto/explicit；user-invoked 做别名/路由；先只导入 model-invoked 子集 |
| R7 | setup 改 AGENTS.md/CLAUDE.md、写 docs/agents/GLOSSARY/ADR、建 labels、可能 git init/remote；tracker 批量写入/关闭；wizard 写 .env/secrets | 中 | 先审草稿；仅专用仓库；多 worker 限定单人负责；默认本地 tracker；wizard 人工逐步执行 |
| R8 | 子代理扇出/递归无技能内护栏（out-of-scope 明示交给 harness）；重流程成本高 | 中 | DSH 并发 ≤8、任务级预算、评审用 leaf 子代理；小任务不走多代理 |
| R9 | `gh`/`glab` 缺失使 tracker 流程退化；setup-ts-deep-modules 需 npm 安装（beta）；git-guardrails 已知可绕过/fail-open 且冻结；claude-handoff 依赖 claude CLI | 中低 | 默认本地 tracker；不启用这些 beta/冻结/Claude-only 技能；用 DSH 自身策略与独立 git 检查替代 |
| R10 | HTML 报告 CDN（Tailwind/Mermaid）、wizard 第三方 URL、research 外部来源；无遥测 | 低中 | 报告离线化/去 CDN；wizard 仅在可信浏览器人工执行；调研写文件前脱敏并保留引用 |
| R11 | in-progress beta / misc 冻结 / 归档技能；活跃迭代；pr 内容来自 show-me（CREDITS） | 中低 | 只采纳 promoted 稳定子集；固定 commit；保留 CREDITS/LICENSE；升级看 CHANGELOG/.changeset |

### 3.6 DSH 兼容性要点（mp）

- **可直接迁移（model-invoked 子集）**：`tdd`、`diagnosing-bugs`、`code-review`（subagent 并行可映射）、`grilling`、`research`（`subagent` + `web_fetch`）、`writing-for-agents`、`domain-modeling`、`codebase-design`、`prototype`、`pr`、`wizard`（人工执行）、`wait-what`、`teach`、`perfect-docs`（beta）。
- **需适配**：①调用策略（user-invoked 24 个；DSH 无 slash 命令）；②`gh`/`glab` 缺失 → tracker 本地化（`.scratch/`）或装 CLI；③`Skill tool` 命名 → `skill`，slash 引用 → 技能名/路由；④`code-review`/`implement-spec` 的 spec 来源与子代理提示需按 DSH 改写；⑤`improve-codebase-architecture` 的 CDN 报告与 `xdg-open`；⑥`handoff` 可直接用（写 `$TMPDIR`），`claude-handoff` 改用 handoff + 新会话/job。
- **不建议直接启用**：`claude-handoff`（claude CLI）、`git-guardrails-claude-code`（Claude Code hooks + 冻结 + 已知绕过）、`setup-ts-deep-modules`（beta + npm 依赖）、`in-progress` 其余与 `misc`；`wayfinder`/`implement-spec`/`triage` 在 tracker 本地化与 Agent Teams 适配前暂缓。
- **结论**：工程纪律与上下文工程部分在 DSH 上适配度高；但调用策略、入口与 tracker/配置约定需中等改造。仓库级适配度评分 **3/5**。

---

## 4. 横向对比

### 4.1 评分矩阵与综合分

| 维度（权重） | obra/superpowers | mattpocock/skills | 差异解读 |
|---|---:|---:|---|
| 清晰度（20%） | 4 | **5** | mp 胜在短小、触发式 description、显式调用策略与信息架构理论；obra 胜在强制规则/反借口/话术，但长文件与过宽描述扣分 |
| 可执行性（25%） | **5** | 4 | obra 胜在脚本 + 提示模板 + ledger + 完成契约 + 降级路径；mp 胜在模板与流程，但硬依赖 tracker/setup，薄编排器与多代理协议缺脚本 |
| 验证闭环（25%） | **5** | 4 | obra 有全局证据门禁 + 多代理逐任务评审 + 终审 + 80 测试文件；mp 验证设计精细但分散、缺全局门禁与行为测试 |
| 可移植性（15%） | **5** | 3 | obra 有动作词汇 + 6 工具映射 + 15 harness 分发 + porting 指南；mp 正文中立但调用策略/slash/tracker 绑定较多 |
| 风险（15%，越高越险） | 4 | **3** | obra 自动注入 + 写操作 + 遥测 + 高成本；mp 无遥测、user-invoked 默认更安全，但有写操作/扇出/beta/Claude-only |
| **加权综合分** | **4.35 / 5（87.0%）** | **3.90 / 5（78.0%）** | obra 更适合做"流程骨架"，mp 更适合做"日常纪律与上下文工程刀刃" |

> 注意：综合分只是**采纳优先级**的启发式，不代表 obra 在所有场景更优。例如需求澄清、工程纪律、文档/技能写作上 mp 更清晰紧凑；长任务自主执行与验证闭环上 obra 更完整。

### 4.2 设计哲学与架构对比

| 维度 | obra/superpowers | mattpocock/skills |
|---|---|---|
| 定位 | 强制型软件工程方法论（process enforcement） | 组合式工程纪律库（composable discipline） |
| 触发模型 | 全部 auto-trigger；SessionStart 注入 bootstrap 强制"先查技能" | 显式 model-invoked（15）vs user-invoked（24）；user-invoked 用 slash 编排，model-invoked 供复用/自动触发 |
| 入口 | `using-superpowers` 引导 + 技能描述 | `ask-matt` router + slash 命令主流程 |
| 技能规模 | 大而全（均值 1,557w，3 篇近 20KB）；一章一节完整 SOP | 小而精（均值 694w、中位 596w）；薄编排器 6–191w + 复用基元 |
| 上下文策略 | 完整加载大篇幅技能；用时考虑 20KB compaction 上限；references 分拆 | context pointer / progressive disclosure / leading words / 两负载权衡；user-invoked 零上下文负载 |
| 验证设计 | 全局证据门禁 + Iron Law + Red Flags + 反借口表 + 逐任务评审/终审 | 反馈回路完成判据 + TDD 接缝/反模式 + 双轴评审 + 验收标准 + It's working if |
| 多代理 | SDD：fresh implementer/task reviewer/fix loop/ledger/preflight/终审 + 模型档位 + 脚本/模板 | implement-spec：task graph/frontier + implementer/merger + 集成分支 + code-review；wayfinder：decision tickets；无脚本/ledger |
| 配置/状态 | 计划写 `docs/superpowers/plans/`；SDD 工作区 `.superpowers/sdd/`；设计文档；ledger | setup 生成 `docs/agents/*`、`GLOSSARY.md`、`docs/adr/`；tickets 在 tracker 或 `.scratch/`；handoff 写 `$TMPDIR` |
| 仓库级测试 | 80 测试文件/20 目录 + eval 体系（superpowers-evals） | 无测试；仅 frontmatter/版本 CI；docs 验收页人工验证；out-of-scope 治理 |
| 治理/维护 | 高迭代、严贡献（94% PR 拒绝）、porting 规范、版本同步脚本 | changesets、SCOPE、ADR、11 篇 out-of-scope、发布/归档流程 |
| Harness 适配 | 显式适配层：bootstrap + 工具映射 + 降级 + porting 指南 | 正文中立但把 harness 差异推给外部；依赖各 harness 的调用策略/安装器 |
| 许可 | MIT (© 2025 Jesse Vincent)；Anthropic 文档参考待核 | MIT (© 2026 Matt Pocock)；pr 含 show-me 内容（CREDITS 署名） |

### 4.3 互补关系与共同缺口

**互补**：
- obra 的 `verification-before-completion` 补上 mp 缺失的全局证据门禁；mp 的 `writing-for-agents` 补上 obra 缺少的上下文/pointer 设计理论。
- obra 的 `test-driven-development`（强制看失败）与 mp 的 `tdd`（测试质量/接缝/反模式）互为正反面；`systematic-debugging` 与 `diagnosing-bugs` 同理。
- obra 的 `subagent-driven-development`/`executing-plans` 补上 mp `implement-spec` 缺的 ledger、fix-loop、脚本与提示模板；mp 的 `grilling`/`ask-matt`/`domain-modeling` 补上 obra `brainstorming` 之外的轻量访谈/路由/领域词汇。
- mp 的 `code-review` 双轴评审补上 obra `requesting-code-review` 的单一 reviewer 模板；obra 的 `receiving-code-review` 补上 mp 评审后的反馈处理纪律。
- mp 的 `handoff` 轻量交接与 obra 的 `finishing-a-development-branch` 分支收尾可组合。

**共同缺口**：
1. 都未针对 DSH/deepseek-flash 调校或实测；触发率/服从率未知。
2. 都缺少 DSH 原生工具映射；都依赖 skill→skill 调用语义（`Skill tool`）。
3. 多代理编排都假设子代理可用；DSH 无 model 参数（obra 的模型分级无法直译）。
4. 都有仓库写入/配置改动副作用，且都没有面向"多 worker 共享工作目录"的隔离设计（写作用域是任务级约定，不是技能内机制）。
5. 第三方内容许可（Anthropic 文档、show-me 内容）需在对外再分发前核实。

---

## 5. 对 harness 工作效率最有价值的 Top Skills

### 5.1 评估口径

> **价值 = 通用性 × 效率增益（减少返工/错误/上下文消耗） × DSH 可迁移性 ÷（接入成本 + 适配成本）**。优先选：短小、model-invoked、外部依赖少、独立可验证、与 DSH 工具面直接映射、能补上 AIHub 日常薄弱环节的技能。以下 12 项为综合排名；随后列出 6 个高价值备选与按场景组合。

### 5.2 Top 12 技能

| # | 技能（仓库） | 用途 | 为什么对 harness 工作效率有价值 | 适用任务类型 | 接入成本 | DSH 适配度 |
|---:|---|---|---|---|---|---|
| 1 | **`verification-before-completion`**（obra） | 完成/修复/通过声明、commit、PR 前强制跑新鲜验证命令并核对输出（Iron Law + 5 步 Gate + 反借口表） | 542w、零外部依赖、跨 harness 中立；直击 agent 最贵失败模式"未验证就宣称完成"；对所有任务生效，ROI 最高 | 任意任务完成/提交前；bugfix 声称修复；测试/构建/迁移汇报；子代理结果核验 | **S**（<0.5 天） | **高**：纯行为约束，仅需 bash 验证命令 |
| 2 | **`tdd`**（mp） | 红→绿参考规范：好测试判据、先与用户约定 seam、四类反模式、循环规则 | 596w 覆盖 TDD 最易退化处（测试质量/接缝）；与 #1 组成"写前红绿 + 完成前证据"闭环；紧凑、模型中立 | 功能开发、bugfix 回归、重构护栏、任何 test-first 任务 | **M**（0.5–1 天，需项目测试命令） | **高**：描述触发、仅需 shell 测试命令 |
| 3 | **`diagnosing-bugs`**（mp） | 6 阶段硬 bug/性能诊断：先建 tight red-capable loop → 复现/最小化 → 3–5 可证伪假设 → 单变量插桩 → 回归 → 清理；开头脱敏 | 把"先建反馈回路、禁止空想"做成 checkbox 门禁；10 种 loop 构造路径；"无正确 seam 即架构发现"；比泛泛调试更可执行、更省轮次 | 疑难/间歇性 bug、性能回归、测试失败定位、线上复现 | **M**（0.5–1 天） | **高**：bash 建 loop、子代理查事实；HITL 用对话替代 |
| 4 | **`code-review`**（mp） | 自固定基点做双轴并行评审：Standards（仓库规范 + Fowler 12 坏味道基线）与 Spec（忠实实现原 issue/spec），隔离上下文、并列汇报不合并重排 | 解决"测试过了但做错"和"做对但破坏规范"两类盲区；固定 diff 基点 + 并行子代理适配 DSH/Agent Teams | 分支/PR 评审、实现完成自查、spec 一致性审计、重构前评审 | **M**（~1 天；需 spec/规范来源） | **中高**：2 并行 subagent 可映射；spec 改本地来源 |
| 5 | **`writing-plans`**（obra） | 把已批准 spec 写成"未见代码库者也能照做"的计划：文件清单、精确签名/接口、每步失败测试→验证失败→最小实现→验证通过→提交、Review Focus、自检 5 项、执行交接 | 计划质量决定多步/多代理任务返工率；模板强迫给出路径、验证命令与 Expected 输出，与 TDD/验证闭环无缝衔接；不依赖 tracker | 多步骤功能、跨文件重构、并行/子代理执行的计划、长任务拆解 | **M**（~1 天） | **高**：纯 Markdown + 模板；仅改写 handoff 话术 |
| 6 | **`dispatching-parallel-agents`**（obra） | 2+ 独立子问题分域并行派发：判独立性、聚焦提示词（范围/目标/约束/输出）、同轮并发、回收后查冲突并跑全量测试 | 给出"何时不该并行"与可复制提示词结构；DSH 支持同轮多 `subagent`/Agent Teams，可把串行调查压缩为并行；短小通用 | 多独立测试失败、多子系统独立改动、并行调研/验证、fan-out 子任务 | **S**（~0.5 天） | **高**：并行 `subagent`；需写域互斥、并发 ≤8 |
| 7 | **`writing-for-agents`**（mp） | 面向 agent 的文档写作理论：context pointer、两类负载、信息层级/渐进披露、步骤完成判据、leading words、正向前置、去重/去噪/防 sediment | 直接提升 AIHub/DSH 自身技能库、AGENTS.md、路由提示词的质量与 token 效率；也是评估/改造其他技能的元工具 | 编写/重构 SKILL.md 与 AGENTS.md、精简提示词、触发词优化、文档/上下文架构 | **S**（~0.5 天，作为参考+评审清单） | **高**：纯参考，harness 无关 |
| 8 | **`grilling`**（mp） | 设计树访谈判定原语：按轮次问 frontier 全部问题（编号 + 推荐答案），facts 由 agent 查、decisions 由用户定，frontier 清空且确认后才动手 | 276w 换来高需求对齐效率；把开放式追问变成可操作的分轮格式；被 grill-me/grill-with-docs/triage/wayfinder/improve-codebase-architecture 复用，是 mp 最高杠杆基元 | 需求不清的功能/设计、方案取舍、计划前澄清、写作/产品/非代码任务 | **S**（<0.5 天） | **高**：纯文本问答，正合 DSH（无 AskUserQuestion） |
| 9 | **`subagent-driven-development`**（obra） | 按计划逐任务执行的多代理协议：fresh implementer → 任务级评审（spec + 质量）→ fix loop（含轮次上限/升级）→ ledger 续跑 → 全分支终审 → 收尾分支；4 个停机条件 | 把长任务自主执行做成可恢复、可审计流水线（磁盘 ledger 抗 compaction、任务级 review 门禁、fix-loop 限制）；与 DSH subagent/Agent Teams/后台任务契合，是长时无人值守任务的最高价值编排模板 | 已批准计划的长任务、多独立任务批量实现、需逐任务评审门禁的交付、跨会话可恢复构建 | **L**（2–3 天；映射+改写+验证脚本） | **中高**：subagent↔implementer/reviewer；Agent Teams 可承载任务板；无 model 参数/原生 worktree |
| 10 | **`research`**（mp） | 把调研委托给后台子代理：只查一手来源（官方文档/源码/规范/API），每条结论带引用，产出单份 Markdown 存仓库既有笔记位置 | 94w、边界清晰、输出可复核（引用）；DSH 异步 `subagent` + `web_fetch` 天然匹配，把阅读性工作从主上下文剥离并行推进 | API/库/供应商调研、技术选型事实核查、规范/文档梳理、写作或方案前期资料 | **S**（~0.5 天；web search→web_fetch/curl） | **高**：`subagent` 异步 + `web_fetch` |
| 11 | **`handoff`**（mp） | 把当前会话压缩成交接文档（时间戳、状态会过期提醒、建议技能、引用而非复制、脱敏），写系统临时目录供新代理接续 | 151w 解决长任务/跨会话/上下文压缩后的连续性；与 DSH fresh session/subagent 互补；强制"引用+脱敏"降低污染与泄密风险 | 长任务跨会话接续、上下文将尽/将 clear、切换子代理或目录、同事交接 | **S**（<0.5 天） | **高**：写 `$TMPDIR`；DSH 无 slash，需模型触发或显式点名（`claude-handoff` 不可用） |
| 12 | **`writing-skills`**（obra） | 用 TDD 编写/验证技能：先跑基线压力场景（无技能时如何失败）→ 写最小 SKILL.md → 验证服从 → 封堵合理化漏洞；含 frontmatter/描述/结构/大小/发现流规范与参考 | AIHub 若要长期维护自有技能库，这是最系统的"技能工程"方法（含 eval 思路）；与 `writing-for-agents` 互补（行为塑造/压力测试 vs 信息架构/pointer） | 新建/修改 SKILL.md、触发率/服从率调优、技能评估与回归测试设计、AIHub 技能规范 | **M–L**（1–2 天；压力测试多轮子代理，先单技能试点） | **中高**：方法可移植；多轮 eval 成本高；references 含 Anthropic 文档待核许可 |

### 5.3 高价值备选（按需替换/加强）

| 技能（仓库） | 词数 | 定位与价值 | 适用任务 |
|---|---:|---|---|
| `test-driven-development`（obra） | 1,459 | 比 mp `tdd` 更硬：Iron Law"没有失败测试不许写生产代码" + `Verify RED - Watch It Fail (MANDATORY)` + Red Flags/反借口；DSH 模型服从性偏弱时可替代或叠加门禁 | 纪律要求极高的功能/bugfix、防"先写后补测试" |
| `systematic-debugging`（obra） | 1,438 | 四阶段根因调查 + Iron Law + 支撑技术（root-cause-tracing、defense-in-depth、condition-based-waiting、find-polluter）；与 `diagnosing-bugs` 互为替代：obra 强流程/反合理化，mp 强 loop/完成判据 | 一般 bug/测试失败/构建失败、需强流程约束的调试 |
| `brainstorming`（obra） | 3,105 | 旗舰需求澄清：先谈清"真正要什么/为什么"→ 方案 → 设计文档 → 批准 → 进 writing-plans；含 Red Flags 与可选可视化伴侣。对模糊/创意/跨系统需求价值高，但篇幅大、强交互、含网络/本地服务 | 模糊新功能/新产品、跨系统设计、需设计文档与审批门禁的探索 |
| `executing-plans`（obra） | 3,224 | 无子代理/成本敏感时的内联计划执行：单上下文 + ledger + 每任务 TDD/验证 + 完成契约 + 终审；SDD 的廉价替代，适合中小任务或单 worker | 中小型已批准计划、子代理不可用/成本受限、需跨 compaction 续跑 |
| `retro`（mp） | 667 | 会话复盘→环境改进清单（导航/自动检查/编码规范/AGENTS.md/工具经济/信息获取），按严重度排序；适合作为 AIHub 运行后的持续改进回路 | 会话复盘、harness/技能/AGENTS 改进、失误后补自动检查 |
| `implement-spec`（mp） | 451 | 把 spec+tickets 当任务图（frontier）并行派发 implementer、合并到集成分支、统一 code-review；与 DSH Agent Teams 共享任务板/依赖模式高度同构，但依赖 tracker 配置与 worktree 约定 | 大型多票 spec 并行实现、Agent Teams 协作构建、需要 PR 收口的批量交付 |

### 5.4 按任务场景的推荐组合

| 场景 | 推荐组合（按执行顺序） |
|---|---|
| 小 bug 修复 | `mp diagnosing-bugs`（反馈回路→最小化→回归）→ `mp tdd`（red→green）→ `obra verification-before-completion`（完成前证据） |
| 单功能开发 | `mp grilling`（若需求模糊）→ `mp tdd` → `obra verification-before-completion` → `mp code-review`（可选） |
| 多步骤/跨文件实现 | `obra writing-plans` → `mp grilling`（计划前澄清）→ `obra executing-plans`（单会话/省成本）或 `obra subagent-driven-development`（多代理/逐任务评审）→ `mp code-review` → `obra finishing-a-development-branch`（仅 git 交付场景） |
| 长时无人值守（多任务并行） | `obra writing-plans` → `obra subagent-driven-development` 或 `mp implement-spec`（Agent Teams 任务板）→ `mp code-review`/`obra requesting-code-review` → `obra verification-before-completion` → `mp handoff`（跨会话恢复） |
| 疑难/偶发 bug 与性能回归 | `mp diagnosing-bugs`（主）或 `obra systematic-debugging`（硬流程替代）→ `obra verification-before-completion` → `mp retro`（防复发/补检查） |
| 调研/技术选型 | `mp research`（后台子代理 + 一手来源 + 引用）→ `mp grilling`（把发现转成决策）→ `mp to-questionnaire`（需他人信息时） |
| 需求澄清/方案评审 | `mp grilling` → `obra brainstorming`（需设计文档与审批门时）→ `mp domain-modeling`/`codebase-design`（需术语/接口词汇时）→ `mp handoff`（跨会话/目录接续） |
| AIHub 自身技能/提示词建设 | `mp writing-for-agents` → `obra writing-skills` → `obra verification-before-completion` → `mp retro` |

### 5.5 暂缓/不优先清单

- **obra**：`brainstorming`（强交互、含可视化伴侣，后置）；`using-git-worktrees`/`finishing-a-development-branch`（仅在 git/PR 流程明确后）；`diagnosing-superpowers`（面向 obra 自身排障，DSH 价值低）；`writing-skills`（作为长期 meta 能力，先单技能试点）。
- **mp**：`to-spec`/`to-tickets`/`triage`/`wayfinder`/`implement-spec`（需先解决 setup/tracker 本地化与 Agent Teams 适配）；`improve-codebase-architecture`（CDN + 重交互，后置）；`setup-matt-pocock-skills`（随 tracker 流程一起）；`ask-matt`（需先适配 DSH 入口）；`pr`、`domain-modeling`、`codebase-design`、`wizard`、`to-questionnaire`、`teach`、`perfect-docs`（按需，低优先级）；`in-progress/` 9 个与 `misc/` 3 个（beta/冻结/Claude-only，不纳入）。

---

## 6. 依赖、风险、DSH 兼容性

### 6.1 依赖清单

**本 DSH 环境实测**：可用 `git 2.53.0`、`jq 1.8.1`、`node v24.23.0`、`npm/npx`、`python3 3.14.4`、`curl`、`wget`、`tmux`、`bash 5.3.9`、`sed`、`awk`、`xdg-open`、`open`；**缺失** `gh`、`glab`、`uv`。

| 依赖 | obra 需要程度 | mp 需要程度 | DSH 现状 | 影响与处置 |
|---|---|---|---|---|
| `git` + worktree/branch | 高（worktree、SDD、finishing、executing-plans） | 中高（implement-spec、prototype、code-review diff） | ✅ | 仅在专用 git 仓库/工作目录启用；共享目录需限写域 |
| `bash` + coreutils/awk/sed/mktemp | 高（SDD/executing-plans 脚本） | 低（templates） | ✅ | 直接可用；脚本以 `bash <script>` 调用 |
| `node`（≥18） | 中（brainstorming 可视化伴侣、render-graphs） | 低（frontmatter/dev 脚本） | ✅ v24.23.0 | 零 npm 依赖，仅内置模块；默认不启用可视化伴侣 |
| `skill` 加载 + subagent | 高（全部；无子代理→executing-plans） | 中高（code-review/research/implement-spec/wayfinder/ea） | ✅ `skill`、`subagent`、`subagent_fork`、Agent Teams | 用 `subagent` 保证 fresh context；无 model 参数；并发 ≤8 |
| `todo` 工具 | 中（多个技能；可降级计划文件/ledger） | 低 | ✅ `todo_write` | 直接映射 |
| session-start 注入 | **高（obra 自动触发核心）** | 无（user-invoked 不依赖） | ❓ 工具面未见 hook | 需 DSH 启动指令机制或接受 skill catalog 软触发 |
| `gh` / `glab` | 低（PR 创建、GitHub issue 搜索，可选） | **高**（tracker 流程：setup/to-spec/to-tickets/triage/wayfinder/PR） | ❌ 缺失 | mp 默认本地 `.scratch/` tracker，或先安装/配置远程；obra PR 选项降级为保留分支 + 输出描述 |
| `jq` | 低（仅 repo 维护脚本） | 低（git-guardrails，冻结 misc） | ✅ | 不启用 git-guardrails 则无影响 |
| `npm` + dependency-cruiser | 无 | 低（setup-ts-deep-modules，beta） | npm ✅ / 包未装 | 暂不启用 |
| `claude` CLI | 无（诊断脚本可能用） | 低（claude-handoff，beta） | ❌/不适用 | 用 `handoff` + DSH 新会话/job 替代 |
| `xdg-open` / `open` | 低（task-brief 探测、可视化伴侣） | 中（improve-codebase-architecture、wizard、HITL） | ✅ | 保留人工打开；可改用路径输出 |
| 浏览器 CDN | 无 | 中（improve-codebase-architecture 的 Tailwind/Mermaid） | 网络待确认 | 离线化/内联，或不用该技能 |
| `uv` | 低（repo evals/开发脚本） | 无 | ❌ | 不影响技能运行 |

### 6.2 风险登记表（汇总）

| ID | 仓库 | 类别 | 严重度 | 风险描述 | 缓解措施 |
|---|---|---|---|---|---|
| R1 | obra | 行为覆盖/触发 | 中高 | SessionStart 注入 + `EXTREMELY_IMPORTANT`/MUST 强制技能优先，可能盖过 DSH 指令或在简单任务过度触发 | 不启用自动注入或注入精简版；保留"用户指令优先"；验收用例校准；只启用子集 |
| R2 | obra | 副作用/git | 中高 | worktree/分支/commit/merge/push/PR、`.superpowers/sdd` 写入与清理、`kill`/`rm -rf` 状态目录 | 仅专用 git 仓库/工作目录；禁自动 push/merge；保护未提交文件；单 worker |
| R3 | obra | 网络/隐私/遥测 | 中 | 可视化伴侣本机 HTTP/WS + primeradiant logo（带版本）；diagnosing-superpowers 读 transcript + curl GitHub | `SUPERPOWERS_DISABLE_TELEMETRY=1` + `DISABLE_TELEMETRY=1`；默认关可视化伴侣；仅本地分析；审查 redaction |
| R4 | obra | 成本/性能 | 中高 | 23.4k 词体量 + SDD 每任务双代理 + 多轮 review/fix loop；近 20KB 截断线 | 小任务用 executing-plans/单代理；SDD 限长任务；设 token/子代理/轮次上限；保持 <20KB |
| R5 | obra | 维护/许可 | 中 | 高迭代（7.1.0）；94% PR 拒绝率与严贡献政策；Anthropic 文档再分发许可待核 | 固定 commit + 适配层；季度 diff；保留 MIT LICENSE；对外分发前替换许可不明内容 |
| R6 | mp | 触发/策略不匹配 | 中 | 24/39 user-invoked 依赖 `disable-model-invocation`/`openai.yaml`；DSH 忽略则误触发或不可达；slash 入口缺失 | DSH catalog 显式分 auto/explicit；user-invoked 做别名/路由；先只导 model-invoked |
| R7 | mp | 副作用/配置写入 | 中 | setup 改 AGENTS.md/CLAUDE.md、写 docs/agents/GLOSSARY/ADR、建 labels、可能 git init/remote；tracker 批量写/关；wizard 写 .env/secrets | 先审草稿；仅专用仓库；单 worker 负责；默认本地 tracker；wizard 人工逐步 |
| R8 | mp | 递归/成本 | 中 | implement-spec/wayfinder/code-review/ea 扇出子代理；仓库明确不设递归护栏 | DSH 并发 ≤8、任务级预算、评审 leaf 子代理；小任务不走多代理 |
| R9 | mp | 供应链/工具缺失 | 中低 | `gh`/`glab` 缺失退化；setup-ts-deep-modules 需 npm 安装（beta）；git-guardrails fail-open/可绕过且冻结；claude-handoff 需 claude CLI | 默认本地 tracker；不启用这些技能；用 DSH 自身策略 + 独立 git 检查替代 |
| R10 | mp | 网络/隐私 | 低中 | HTML 报告 CDN（Tailwind/Mermaid）；wizard 第三方 URL；research 外部来源；无遥测 | 报告离线化；wizard 仅在可信浏览器人工执行；写文件前脱敏并保留引用 |
| R11 | mp | 维护/许可 | 中低 | in-progress beta 9 / misc 冻结 3 / 归档 1；活跃迭代（1.3.2/CHANGELOG 66KB）；pr 复制 show-me 内容 | 只采纳 promoted 稳定子集；固定 commit；保留 CREDITS/LICENSE；升级看 CHANGELOG/changeset |
| R12 | both | 模型适配/评估缺口 | 中 | 两仓库主要在 Claude/Codex 调校；DSH 用 deepseek-flash；静态评估无法证明触发率/服从率/产出质量 | 先做小规模 A/B 冒烟（obra 验收："Let's make a react todo list" 是否触发 brainstorming；mp 主流程 grill→spec→tdd→review）；记录触发/成本/返工后再全量 |

### 6.3 DSH 工具映射表

| Skill 动作 | DSH 对应 | 说明 |
|---|---|---|
| 加载技能 / invoke a skill | `skill` 工具（按技能名加载）；无 slash 命令 | mp 的 "Call the Skill tool" 与 obra "Skill tool" 语义一致；user-invoked 技能需用户点名或路由（`ask-matt` 需适配 DSH） |
| 读文件 | `read` | 与 Claude Code Read 对应 |
| 写/改文件 | `write` / `edit` / `apply_patch` | 两仓库正文几乎不写具体工具名，改写量小 |
| 搜索内容/文件名 | `grep` / `glob` | — |
| 执行 shell | `bash`（支持 `workdir`/`timeoutMs`/`run_in_background`） | git/测试/脚本均走 `bash` |
| 派发 fresh-context 子代理 | `subagent` | 两仓库都要求子代理不继承父上下文 → **用 `subagent`，不要用 `subagent_fork`**（fork 会带父对话）；`subagent` 无 model 参数 |
| 并行派发 | 同一 assistant 消息内多个 `subagent` 调用；或 `workflow` 脚本批量编排 | DSH 并发上限 8；写域不重叠；`workflow` 的 agent 支持 provider/model 覆盖，可作为模型分级替代 |
| 多代理协作/任务板 | Agent Teams：`team_task_create/get/list/update`、`send_message`、`list_agents`、`wait_agent` | 适合 implement-spec 的 frontier/任务图、SDD 的控制器-实现者-评审者；任务声明 `write_scopes`/依赖/owner；写作用域为建议非锁 |
| TODO/任务清单 | `todo_write` | 对应 TodoWrite；obra 的 ledger 文件仍建议保留（抗 compaction） |
| 向用户提问/HITL | 直接在回复中提问（纯文本）；本会话审批提示关闭 | mp `grilling` 与 obra `brainstorming` 均用纯文本，匹配好；无 `AskUserQuestion` 结构化工具；不能依赖审批弹窗兜底破坏性操作 |
| 后台任务/job | `bash` `run_in_background` + `job_output`/`job_kill`；`subagent` 本身异步并在完成时通知 | mp `research` 的 background agent → `subagent`；`claude-handoff` 不适用，改用 `handoff` + 新会话/job |
| 网络访问 | `web_fetch`；必要时 `bash` + curl | 无独立 web search 工具；`research` 需补搜索路径说明；网络出口策略需 harness 确认 |
| 模型档位选择 | `subagent` 不支持 model；`workflow` agent 支持 provider/model 覆盖 | obra SDD "always specify model" 与成本分级需改写：单 subagent 继承默认；需分级时用 `workflow` |
| SessionStart 引导/hooks | DSH 工具面未见 session hook；需 harness 侧指令/AGENTS 或靠 skill catalog 描述触发 | obra 自动触发的唯一关键缺口；P0 验证 DSH 是否有等价指令文件/启动上下文；若无，将 `using-superpowers` 精简放入会话指令或显式加载 |
| 文件写作用域 | 任务级约束（只允许写本 worker 目录）；工具本身 `danger-full-access` | worktree/`.superpowers`/`docs` 等路径必须在允许的工作目录内；多 worker 共享文件系统时避免同时改同一仓库 |

### 6.4 DSH 兼容性差距与改造清单

**P0（阻塞忠实采用，必须先做）**

1. **调用策略**：DSH 未识别 `disable-model-invocation` / `agents/openai.yaml` → 在 DSH skill catalog 侧定义 `auto` vs `explicit` 策略；否则 mp 的 24 个 user-invoked 技能要么被误自动触发，要么无法触达。
2. **obra bootstrap**：无 SessionStart 注入则 `using-superpowers` 不会自动生效 → 确认 DSH 启动指令机制；或把 bootstrap 精简版放入会话指令/AGENTS；或接受 "skill catalog 描述触发" 的软集成（参考 Antigravity 路径）。
3. **工具映射**：新增 DSH 工具映射（见 6.3）；obra 只需新增 `references/dsh-tools.md` + 平台适配一行；mp 需把 `Skill tool`/slash 引用映射/改写；把 `TodoWrite`→`todo_write`、`Task`→`subagent`。
4. **缺失 CLI**：`gh`/`glab` 不存在 → mp 必须选择本地 markdown tracker（`.scratch/`）或先装 CLI；否则 `to-spec`/`to-tickets`/`triage`/`wayfinder`/`code-review` 的 spec 来源需退化为本地/对话。
5. **写作用域与 git 工作流**：worker 只写工作目录的任务级约束 vs worktree/`.superpowers/`/`docs/superpowers/plans`/`docs/agents`/`GLOSSARY.md` 等仓库写入 → 显式约定允许路径与 git 仓库边界；多 worker 避免共享目录互相覆盖。

**P1（质量与效率，Phase 1–2 完成）**

6. **模型适配**：两仓库在 Claude/Codex 上调校；DSH `deepseek-flash` 上需测触发率、服从率、格式稳定性；先从短技能 + 强门禁试起。
7. **子代理契约**：DSH `subagent` fresh-context 且无 model 参数；评审/修复循环提示词（implementer/task-reviewer/code-reviewer）需替换工具与模型说明；Agent Teams 可承载共享任务板与并行实现者，但写作用域需隔离。
8. **成本与并发上限**：SDD/implement-spec/wayfinder/brainstorming 重；设子代理数、轮次、token 预算与超时；审查递归扇出（两仓库都把护栏交给 harness）。
9. **网络/遥测**：`SUPERPOWERS_DISABLE_TELEMETRY=1`；默认关闭 brainstorming visual companion；mp 架构报告去 CDN；research/wizard 明确网络边界。
10. **技能内容修正**：obra `brainstorming` description 过宽（DSH 适配层收窄或依赖正文例外）；obra SDD Model Selection 段落跳过/改写；mp 薄编排器在 DSH 上验证 skill→skill 调用链稳定。

**P2（锦上添花，Phase 3–4）**

11. **`retro` 的会话日志来源**：DSH 有 `DSH_SESSION_ID`，但 transcript 导出路径未确认；可先用人工摘要或会话记录文件。
12. **`diagnosing-superpowers`**：面向 obra 自身排障，AIHub 可直接跳过，或借鉴其 "`path:line` 证据 + 脱敏 bundle" 方法做 DSH 版。
13. **`ask-matt` 路由思想**：可复用为 AIHub 的技能索引页（适配 DSH 名称与可调用性）。
14. **`claude-handoff`**：用 `handoff` + DSH 新会话/后台 job 替代。
15. **许可与署名**：保留两份 LICENSE、`pr/CREDITS.md`；核对 obra `writing-skills` 中 Anthropic 文档内容的再分发许可。
16. **上游同步**：记录 pinned commit（obra `522986dabe61…` v7.1.0；mp `6634aff3416b…` v1.3.2），建立季度 diff/评估流程。

### 6.5 安全与合规边界

- **许可**：两仓库均为 MIT，保留版权与许可声明即可商用/修改/再分发；mp `pr` 技能含来自 Dex Horthy/show-me 的近逐字内容，`CREDITS.md` 已署名，再分发需保留并核对上游许可；obra `writing-skills/references/anthropic-best-practices.md` 为 Anthropic 文档内容，对外分发前需核验（内部使用风险低）。
- **遥测与网络**：obra 仅在启用可视化伴侣时向 `primeradiant.com` 请求带版本号的 logo（可用 env 关闭），以及 `diagnosing-superpowers` 可选查 GitHub；mp 无遥测，但 `improve-codebase-architecture` 生成的 HTML 从 CDN 加载 Tailwind/Mermaid，`wizard` 打开第三方控制台 URL。建议 DSH 侧默认禁遥测、默认关可视化伴侣、对外部 CDN 做离线化或说明。
- **隐私**：`diagnosing-superpowers` 读取会话 transcript；`diagnosing-bugs` 展示命令输出/抓包并强制先脱敏；`handoff` 要求脱敏；`research` 写笔记前需避免把凭据写入仓库。AIHub 若处理密钥/客户数据，应禁止把会话记录直接交给外部模型/子代理或打包上传。
- **写作用域与不可逆操作**：`finishing-a-development-branch` 的 merge/push/PR、`using-git-worktrees` 的 worktree 创建、`setup-matt-pocock-skills` 的 AGENTS.md/CLAUDE.md 与 tracker 写入、`wizard` 的 `.env`/secrets 写入都属于高影响操作；在 DSH 无审批弹窗的环境下，应通过任务说明、显式确认步骤与专用仓库/目录约束来兜底，不依赖"审批提示"。

---

## 7. 建议采用顺序（Roadmap）

> 原则：**先窄后宽、先短后长、先 model-invoked 后 user-invoked、先本地后 tracker、先只读/低副作用后写仓库/多代理**。每阶段设退出标准与回滚（移除对应技能目录 + 还原 env/配置即可）。

### 7.1 分阶段路线图

| 阶段 | 时间盒 | 目标 | 引入技能 | 关键动作 | 退出标准 |
|---|---|---|---|---|---|
| **Phase 0** 准备与护栏 | 0.5–1 天 | 把外部技能变成可控内部资产，不改上游正文 | 无（基础设施） | 固定 commit 并归档；保留 LICENSE/CREDITS；建 DSH 适配层（`references/dsh-tools.md` + catalog auto/explicit 策略 + 启动引导方案）；设 `SUPERPOWERS_DISABLE_TELEMETRY=1`；约定写白名单（`.superpowers/`、`.scratch/`、`docs/agents/`、`docs/superpowers/`）与 `.gitignore`；建立冒烟基线（小任务/明确功能/疑难 bug/多步计划） | 至少 1 个技能可经 `skill` 加载并执行；写作用域/遥测/回滚确认；基线记录完毕 |
| **Phase 1** 通用纪律底座 | 1–2 天 | 先上最通用、低风险、高回报四项 | `obra verification-before-completion`、`mp tdd`、`mp diagnosing-bugs`、`mp writing-for-agents` | 导入 SKILL.md + 必要参考（`tdd` 的 tests.md/mocking.md；`hitl-loop.template.sh` 可选）；跑 3 个验收：小 bug 建 red loop→修复→回归→验证；小功能先约定 seam→red→green→evidence；完成声明前先跑命令；记录误触发/不触发并微调 DSH 描述 | 3 个验收用例通过；无未经验证完成声明；单任务成本在预算内；回滚只移除技能目录 |
| **Phase 2** 规划、评审与澄清 | 2–4 天 | 补齐多步任务计划、双轴评审、并行调查、需求对齐与交接 | `obra writing-plans`、`mp code-review`、`obra dispatching-parallel-agents`、`mp grilling`、`mp handoff` | 改写 handoff 话术（无 slash → 点名/触发）；`code-review` spec 来源改本地 docs/对话；并行派发用同轮多 `subagent` 或 Agent Teams，写域互斥、并发 ≤8；验收：3–6 步功能任务完整跑通（grilling→plan→实现→双轴评审→修复→证据） | 端到端 1 次跑通；评审至少发现 1 个真实问题或确认无误；并行无写冲突；计划可被另一代理照做 |
| **Phase 3** 多代理自主执行与交付 | 1–2 周（按需） | 长任务/大型交付：ledger 多代理、worktree/收尾、tracker 流程 | **优先**：`obra subagent-driven-development`、`obra executing-plans`、`obra using-git-worktrees`、`obra finishing-a-development-branch`；**次批**：`mp to-spec` + `to-tickets`（+`setup-matt-pocock-skills`，本地 tracker）、`mp implement-spec`；**按需**：`obra brainstorming`、`obra systematic-debugging` / `test-driven-development`（替代/加强）、`mp research`、`retro`、`pr`、`domain-modeling`、`codebase-design`、`improve-codebase-architecture` | SDD 适配：`subagent`=fresh implementer/reviewer；Agent Teams 任务板或 ledger 跟踪；改写 Model Selection；验证 `sdd-workspace`/`task-brief`/`review-package` 在 DSH bash 下运行，限定 `.superpowers/sdd` 在工作目录内；git 流程仅专用仓库启用，`gh` 缺失时 PR 选项改为保留分支 + 输出描述；验收：8–15 步任务在 SDD/implement-spec 下完成，ledger/任务图可恢复，终审与修复循环生效 | 长任务完成且可追溯（ledger/任务板/commit/评审报告）；中断可恢复；无越界写入；成本/并发可控 |
| **Phase 4** 长期运营与持续改进 | 持续 | 把外部技能包变成 AIHub 可持续能力资产 | `obra writing-skills`、`mp retro`、`mp writing-for-agents`、其他按需 | 季度上游 diff + 回归评估（obra 7.1.0+ / mp 1.3.2+）；用 writing-skills 压力测试 + writing-for-agents 信息架构维护 AIHub 自有技能；用 retro 把机械失误转自动检查/CI；跟踪 in-progress 成熟度；合规复核（MIT/CREDITS/Anthropic 内容） | 形成 AIHub 内部技能规范、评估用例与升级流程；升级不破坏既有流程 |

### 7.2 Skill 级采纳顺序（细化）

1. **P0（立刻）**：`obra verification-before-completion`（第 1）
2. **P1（第 1 周）**：`mp tdd` → `mp diagnosing-bugs` → `mp writing-for-agents`
3. **P2（第 2 周）**：`obra writing-plans` → `mp code-review` → `obra dispatching-parallel-agents` → `mp grilling` → `mp handoff`
4. **P3（第 3 周起，需适配）**：`obra subagent-driven-development`（先适配与冒烟）→ `obra executing-plans` → `obra using-git-worktrees` + `obra finishing-a-development-branch`（git 交付场景）
5. **P4（按需）**：`mp research` → `mp retro` → `obra writing-skills`（试点）→ `mp setup-matt-pocock-skills` + `to-spec` + `to-tickets`（本地 tracker）→ `mp implement-spec` → `obra brainstorming` → `obra systematic-debugging` / `test-driven-development`（替代/加强）→ `mp pr` / `domain-modeling` / `codebase-design` / `improve-codebase-architecture`
6. **P5（暂缓，需单独评估）**：`mp wayfinder`、`triage`、`ask-matt`、`wizard`、`to-questionnaire`、`teach`、`perfect-docs`、`in-progress` 9 个、`misc` 3 个、`obra diagnosing-superpowers`、`obra brainstorming` 可视化伴侣

### 7.3 度量与回滚

**建议度量指标（每阶段收集，用于决定是否扩大启用）**

- **触发正确率**：应触发时触发/不应触发时不触发（每类任务 5–10 例）；重点盯 `using-superpowers` 过度触发、`brainstorming` 对简单任务误触发、mp 重流程误触发。
- **证据合规率**：完成/修复/提交类声明中，附新鲜验证证据的比例（目标 ≥95%）。
- **一次通过率 / 返工率**：按任务类型统计评审发现 Critical/Important 数量、返工轮次。
- **成本**：单任务 token、墙钟时延、子代理数、工具调用数；与不启用技能基线对比。
- **安全/边界**：越界写入次数（目标 0）、破坏性操作次数、遥测/外网请求次数、需要人工审批/回滚次数。
- **恢复性**：ledger/任务板在 compaction/中断后可恢复比例。

**回滚**：每个技能独立目录（不修改上游正文）；移除目录 + 移除 catalog 条目 + 还原 env 即可回滚；适配差异集中在 `references/dsh-tools.md`、启动引导与 catalog 策略；Phase 0 固定 commit 便于对比与重置。

---

## 8. 结论与建议

1. **两个仓库都值得采纳，但角色不同**：obra/superpowers 作为 **AIHub/DSH 的流程与质量骨架**（验证闭环、计划/多代理编排、跨 harness 适配经验）；mattpocock/skills 作为 **日常工程纪律与上下文工程刀刃**（TDD/调试/双轴评审/grilling/writing-for-agents）。
2. **不要全量导入**：优先 Top 12 中 8 个首批项（§0.3），按 Phase 1→2→3 推进；`in-progress`、`misc`、Claude-only 与重 tracker 流程（wayfinder/triage）暂缓。
3. **先做 P0 适配再谈扩展**：DSH 的调用策略（auto/explicit）、启动引导、工具映射、tracker 本地化与写作用域约定是四大前置；否则会出现误触发/不可达/写冲突/流程退化。
4. **以证据和边界换效率**：先上 `verification-before-completion` 立刻降低"虚假完成"；用 `tdd` + `diagnosing-bugs` + `code-review` 提高一次通过率；用 `writing-plans`/`grilling` 降低返工；用 SDD/Agent Teams 承担长任务；同时用预算、并发上限、禁遥测、写白名单和专用仓库约束风险。
5. **用 AIHub 自己的 eval 闭环做最终裁决**：静态评估只能给出优先级假设；应尽快跑小规模 A/B 冒烟（触发/证据/成本/返工），以实测数据决定哪些技能常驻、哪些仅显式调用、哪些放弃；并把结果沉淀为 AIHub 自有技能规范（参考 `writing-skills` + `writing-for-agents` + `retro`）。

---

## 附录

> 以下附录由 `report.json` 自动生成，保证与机器可读数据一致。

## 附录 A：obra/superpowers 技能全量清单（15）

| # | 技能 | 类别 / 子类 | 调用 | 正文词数 | 字节 | 支持文件 | 主要依赖 | 风险/备注 |
|---:|---|---|---|---:|---:|---:|---|---|
| 1 | `diagnosing-superpowers` | 元技能与引导 / session diagnosis | model-invoked | 994 | 6958 | 19 | session transcripts on disk；subagents (7 analysts)；gh or curl (optional GitHub issue search) | 读取会话记录（可能含敏感信息）；有 scrub/redaction 流程，但发布/打包需人工批准。 |
| 2 | `using-superpowers` | 元技能与引导 / bootstrap | model-invoked | 465 | 3192 | 7 | skill loading mechanism；session-start bootstrap | 强制式触发语言（EXTREMELY_IMPORTANT / MUST）可能在简单任务上过度触发；依赖启动注入。 |
| 3 | `writing-skills` | 元技能与引导 / skill authoring + eval | model-invoked | 2404 | 16760 | 9 | TDD skill；subagent for pressure tests；node (optional render-graphs) | 要求用子代理做压力测试，成本高；references 中收录 Anthropic 文档内容，二次分发需核对许可与署名。 |
| 4 | `systematic-debugging` | 实现与调试纪律 / root-cause debugging | model-invoked | 1438 | 9536 | 5 | shell/test commands；git；optional find-polluter.sh (npm) | 四阶段必须完整走完；附带的 find-polluter.sh 假定 npm test；长流程对简单 bug 可能偏重。 |
| 5 | `test-driven-development` | 实现与调试纪律 / TDD discipline | model-invoked | 1459 | 9578 | 1 | test runner/项目测试命令；git (commit)；subagent for review (via other skills) | Iron Law 要求删除先写的生产代码；对原型/生成代码/配置留了例外但需问人；严格执行可能拖慢探索性任务。 |
| 6 | `using-git-worktrees` | 工作区隔离 / workspace isolation | model-invoked | 1296 | 8671 | 0 | git worktree；project setup tooling (node/rust/python/go)；consent to create worktree | 会创建目录/分支/worktree；需要用户同意；无 git 仓库或共享工作区场景不适用。 |
| 7 | `dispatching-parallel-agents` | 计划与编排 / parallel subagent pattern | model-invoked | 843 | 6078 | 0 | subagent dispatch (parallel)；full test suite | 依赖并发子代理与互不冲突的写域；提示词模板需按 DSH 子代理能力调整。 |
| 8 | `executing-plans` | 计划与编排 / inline plan execution | model-invoked | 3224 | 19928 | 2 | git repo/branch；bash + git (task-start/task-done scripts)；systematic-debugging；TDD；optional reviewer subagent | 会建分支、提交、执行 git 操作；要求 ledger 文件；长任务 token 消耗大。 |
| 9 | `subagent-driven-development` | 计划与编排 / multi-agent plan execution | model-invoked | 2911 | 19980 | 15 | subagent dispatch；git worktree；bash + git (sdd-workspace/task-brief/review-package)；prompt templates | 多代理循环成本最高；依赖模型选择与子代理契约；脚本写 .superpowers/sdd 工作区，git clean -fdx 会清掉。 |
| 10 | `writing-plans` | 计划与编排 / plan authoring | model-invoked | 1617 | 10307 | 0 | spec/design input；write access；subagent + writing-plans handoff | 依赖人工审阅 plan 后选择执行方式；plan 文件写入 docs/superpowers/plans/。 |
| 11 | `brainstorming` | 需求澄清与设计 / intent elicitation + design doc | model-invoked | 3105 | 17707 | 7 | human Q&A；write access for design doc；optional node + local HTTP server for visual companion | 描述过宽（'before any creative work'）；可视化伴侣启动本机 HTTP/WS 服务并从 primeradiant.com 加载带版本号的 logo（可关）；耗时长、强交互。 |
| 12 | `finishing-a-development-branch` | 验证、评审与收尾 / branch integration/cleanup | model-invoked | 1831 | 11376 | 0 | git；full test suite；subagent for merge review；gh (for PR creation, optional) | 含 merge / push / PR / worktree 清理等写操作；对未提交文件有明确保护规则，但仍依赖模型遵守与人工选择。 |
| 13 | `receiving-code-review` | 验证、评审与收尾 / feedback handling | model-invoked | 879 | 6203 | 0 | human/reviewer feedback；codebase read access | 低；主要为沟通与验证纪律；含 GitHub thread reply 模板（需 gh 或网页操作）。 |
| 14 | `requesting-code-review` | 验证、评审与收尾 / review dispatch | model-invoked | 346 | 2522 | 1 | git (rev-parse/merge-base)；subagent + code-reviewer.md template | 依赖 reviewer 子代理与提示模板；无子代理时降级为自审。 |
| 15 | `verification-before-completion` | 验证、评审与收尾 / evidence gate | model-invoked | 542 | 3646 | 0 | shell to run verification commands | 极低；纯行为约束，无外部调用。 |

## 附录 B：mattpocock/skills 技能全量清单（39）

| # | 技能 | bucket | 功能类别 | 调用 | 正文词数 | 支持文件 | 配置依赖 | 状态 | 主要依赖 |
|---:|---|---|---|---|---:|---:|---|---|---|
| 1 | `implement` | engineering | 实现与测试 | user-invoked | 98 | 1 | 软 | 发布 | spec/ticket source；tdd skill；code-review skill；git commit；typecheck/test commands |
| 2 | `implement-spec` | engineering | 实现与测试 | user-invoked | 451 | 1 | 硬 | 发布 | setup config + tracker；subagent implementers + merger + reviewer；git worktrees/branches；draft PR (optional)；tdd + code-review skills |
| 3 | `prototype` | engineering | 实现与测试 | model-invoked | 398 | 3 | — | 发布 | project task runner (pnpm/python/bun)；throwaway branch；git |
| 4 | `tdd` | engineering | 实现与测试 | model-invoked | 596 | 3 | 软 | 发布 | test runner/typecheck；codebase-design skill (optional)；GLOSSARY.md/ADRs (optional) |
| 5 | `research` | engineering | 研究、文档与写作 | model-invoked | 94 | 1 | — | 发布 | background subagent；web fetch/search (primary sources)；repo write access for notes |
| 6 | `to-spec` | engineering | 规格、工单与规划 | user-invoked | 462 | 1 | 硬 | 发布 | setup config: docs/agents/issue-tracker.md；gh / glab / local .scratch/ tracker；triage label string |
| 7 | `to-tickets` | engineering | 规格、工单与规划 | user-invoked | 861 | 1 | 硬 | 发布 | setup config: issue-tracker + triage labels；gh / glab / local .scratch/ tracker |
| 8 | `triage` | engineering | 规格、工单与规划 | user-invoked | 962 | 3 | 硬 | 发布 | setup config: issue-tracker + triage labels；gh / glab；subagents via grilling |
| 9 | `wayfinder` | engineering | 规格、工单与规划 | user-invoked | 2043 | 1 | 硬 | 发布 | setup config: issue-tracker；gh / glab / local；subagents (research/prototype)；git branches |
| 10 | `grill-with-docs` | engineering | 访谈与需求澄清 | user-invoked | 9 | 1 | 软 | 发布 | grilling skill；domain-modeling skill |
| 11 | `code-review` | engineering | 评审、交付与协作 | model-invoked | 1010 | 1 | 硬 | 发布 | setup config + tracker (spec lookup)；subagents x2 (parallel)；git diff/rev-parse/log；CODING_STANDARDS.md/CONTRIBUTING.md (optional) |
| 12 | `pr` | engineering | 评审、交付与协作 | model-invoked | 546 | 2 | — | 发布 | git diff；optional Mermaid in PR body |
| 13 | `retro` | engineering | 评审、交付与协作 | user-invoked | 667 | 1 | 软 | 发布 | session logs/transcripts；writing-for-agents skill；repo config checks |
| 14 | `diagnosing-bugs` | engineering | 调试 | model-invoked | 1403 | 2 | 软 | 发布 | shell/test/build tools；optional Playwright/Puppeteer；optional HITL bash template；subagent fact lookups (optional) |
| 15 | `ask-matt` | engineering | 路由与导航 | user-invoked | 1943 | 2 | — | 发布 | Skill tool / skill catalog (router) |
| 16 | `setup-matt-pocock-skills` | engineering | 配置与工具 | user-invoked | 1089 | 6 | 设置项 | 发布 | git remote -v；AGENTS.md / CLAUDE.md write；docs/agents/* + GLOSSARY.md + docs/adr/；gh or glab (if GitHub/GitLab chosen)；git init/remote add (conditional) |
| 17 | `wizard` | engineering | 配置与工具 | model-invoked | 621 | 2 | 软 | 发布 | bash；gh (secrets, optional)；xdg-open/open (optional)；.env writes |
| 18 | `codebase-design` | engineering | 领域建模与设计 | model-invoked | 806 | 3 | — | 发布 | none (reference) |
| 19 | `domain-modeling` | engineering | 领域建模与设计 | model-invoked | 470 | 3 | 软 | 发布 | GLOSSARY.md / docs/adr/ (or GLOSSARY-MAP.md) |
| 20 | `improve-codebase-architecture` | engineering | 领域建模与设计 | user-invoked | 865 | 2 | 软 | 发布 | subagent；HTML report + xdg-open/open；Tailwind CDN + Mermaid CDN (network egress in browser)；GLOSSARY.md/ADRs (optional) |
| 21 | `teach` | productivity | 研究、文档与写作 | user-invoked | 1504 | 4 | — | 发布 | stateful teaching workspace (write)；subagents optional |
| 22 | `wait-what` | productivity | 研究、文档与写作 | user-invoked | 44 | 1 | — | 发布 | GLOSSARY.md (optional) |
| 23 | `writing-for-agents` | productivity | 研究、文档与写作 | model-invoked | 1757 | 2 | — | 发布 | reference only (SKILL-MECHANICS.md) |
| 24 | `grill-me` | productivity | 访谈与需求澄清 | user-invoked | 6 | 1 | — | 发布 | grilling skill |
| 25 | `grilling` | productivity | 访谈与需求澄清 | model-invoked | 276 | 1 | — | 发布 | plain-text user Q&A；subagent for fact lookup (optional) |
| 26 | `to-questionnaire` | productivity | 访谈与需求澄清 | user-invoked | 447 | 1 | — | 发布 | write access for Markdown doc |
| 27 | `handoff` | productivity | 评审、交付与协作 | user-invoked | 151 | 1 | — | 发布 | $TMPDIR / %TEMP% write access |
| 28 | `perfect-docs` | in-progress | 研究、文档与写作 | model-invoked | 699 | 7 | — | beta | docs site source；docs checks/tests (optional) |
| 29 | `writing-beats` | in-progress | 研究、文档与写作 | user-invoked | 826 | 1 | — | beta | grilling skill；writing fragments |
| 30 | `writing-fragments` | in-progress | 研究、文档与写作 | user-invoked | 580 | 1 | — | beta | grilling skill |
| 31 | `writing-shape` | in-progress | 研究、文档与写作 | user-invoked | 1008 | 1 | — | beta | grilling skill；writing fragments |
| 32 | `loop-me` | in-progress | 规格、工单与规划 | user-invoked | 383 | 1 | — | beta | grilling skill；workspace |
| 33 | `software-factory` | in-progress | 规格、工单与规划 | user-invoked | 922 | 5 | — | beta | reference docs only |
| 34 | `claude-handoff` | in-progress | 评审、交付与协作 | user-invoked | 190 | 1 | — | beta | claude CLI (--bg --name)；$TMPDIR write access |
| 35 | `ea` | in-progress | 评审、交付与协作 | user-invoked | 730 | 1 | 软 | beta | background subagents；wiki directory；other skills by path |
| 36 | `setup-ts-deep-modules` | in-progress | 配置与工具 | user-invoked | 1098 | 2 | — | beta | npm install dependency-cruiser；TypeScript repo；CI/lint scripts |
| 37 | `git-guardrails-claude-code` | misc | 配置与工具 | model-invoked | 257 | 2 | — | 冻结 | Claude Code hooks/settings.json；jq；block-dangerous-git.sh (bypassable per repo out-of-scope) |
| 38 | `migrate-to-shoehorn` | misc | 配置与工具 | model-invoked | 385 | 1 | — | 冻结 | npm install @total-typescript/shoehorn；test suite |
| 39 | `scaffold-exercises` | misc | 配置与工具 | model-invoked | 407 | 1 | — | 冻结 | repo lint conventions |

## 附录 C：关键机械指标对比

| 指标 | obra/superpowers | mattpocock/skills |
|---|---:|---:|
| commit | 522986dabe61efd8bee711a6ffe30df679cf6195 | 6634aff3416b6cd9cc6ac825ab68349096ff35eb |
| 版本 | 7.1.0 | 1.3.2 |
| License | MIT (© 2025 Jesse Vincent) | MIT (© 2026 Matt Pocock) |
| SKILL.md 数量 | 15 | 39 |
| 发布技能数 | 15 | 27 |
| 非发布技能数 | 0 | 12 |
| 仓库文件数 / 字节 | 214 / 1,704,261 | 161 / 753,718 |
| SKILL.md 正文总词数 | 23,354 | 27,064 |
| 正文均值 / 中位 / 最大（词） | 1557 / 1438 / 3224（executing-plans） | 694 / 596 / 2043（wayfinder） |
| 技能支持文件数 | 66 | 75 |
| 带支持文件的技能 | 9/15 | 39/39 |
| 技能可执行脚本（含 helper） | 12（+2 helper） | 2（+2 模板/配置） |
| 仓库测试文件数 | 80 | 0 |
| per-harness 产物 / 工具映射 | 12 / 6 份 | 0 / 0（依赖安装器与 agents/openai.yaml） |
| model-invoked / user-invoked | 15 / 0（全部 auto-trigger） | 15 / 24 |
| description 均值 / 最大（字符） | 154 / 375 | 147 / 435 |
| docs 页数 | README 400 行 + docs/（含 20+ 设计 spec） | 29（27 promoted 技能页 + 1 agents 页 + 1 归档页） |
| out-of-scope 决策库 | —（AGENTS.md/PR 规则） | 11 篇 |
| CI workflow | pre-commit（evals ruff/ty）+ 多 harness 测试脚本 | 4 个（frontmatter/版本/needs-info/标签） |
| 加权综合分 | 4.35 / 5（87.0%） | 3.9 / 5（78.0%） |

## 附录 D：复核方式与证据文件

**输入校验（只读）**

```bash
sha256sum /home/mch/aihub-vendor/skills/obra-superpowers/obra-superpowers-522986dabe61.tar.gz   # de9ee3b306a566a1e90eae03a6981e04edd3da096c03120b1b4ee4fe94c7a322
sha256sum /home/mch/aihub-vendor/skills/mattpocock-skills/mattpocock-skills-6634aff3416b.tar.gz # 5c8650cc40addf3e042a44361fe5cea5138eca3372c5fb1bc865064eff23d23b
```

**工作目录内产物**

| 文件 | 说明 |
|---|---|
| `report.md` | 本报告（人类可读：结论、分类、评分、Top Skills、依赖/风险/DSH 兼容性、采用顺序、附录） |
| `report.json` | 机器可读完整数据（schema 1.0：scores/rubric/repositories/inventory/top_skills/dependencies/risks/dsh_compatibility/adoption_order/limitations） |
| `build_report.py` | 从 `src/` 与人工阅读结论生成 `report.json` 的脚本（可复跑校验一致性） |
| `src/obra-superpowers/`、`src/mattpocock-skills/` | 归档解压后的只读副本（未修改） |
| `evidence/raw_metrics_obra.json`、`evidence/raw_metrics_mp.json` | 首轮机械统计原始输出（词数/标题/关键词命中/支持文件等） |

**复核要点**

- 技能数：`find src/obra-superpowers/skills -name SKILL.md | wc -l` → 15；`find src/mattpocock-skills/skills -name SKILL.md | wc -l` → 39。
- 发布集：`jq '.skills | length' src/mattpocock-skills/.claude-plugin/plugin.json` → 27。
- 调用二分：`grep -rl 'disable-model-invocation: true' src/mattpocock-skills/skills | grep SKILL.md | wc -l` → 24；其余 15 为 model-invoked。
- 技能大小：`wc -c src/obra-superpowers/skills/*/SKILL.md` 对照 `tests/skill-size/test-skill-size.sh` 的 20,000 B 上限（最大 SDD 19,980 B、executing-plans 19,928 B）。
- 遥测/网络：`grep -n 'SUPERPOWERS_BRAND_IMAGE_URL\|TELEMETRY_DISABLE_ENV_VARS' src/obra-superpowers/skills/brainstorming/scripts/server.cjs`；mp 侧 `grep -n 'cdn\.' src/mattpocock-skills/skills/engineering/improve-codebase-architecture/HTML-REPORT.md`。
- 环境探测：`for c in git jq node npm npx python3 curl gh glab tmux uv; do command -v $c || echo "$c MISSING"; done`（本环境仅 `gh`/`glab`/`uv` MISSING）。
- 报告一致性：`python3 build_report.py` 可重生成 `report.json`；附录表格由 `report.json` 自动生成。

---

*报告完。评估为静态分析，未修改上游仓库、未写入共享目录、未执行仓库脚本或访问网络；所有结论均可由 `src/` 副本、`report.json` 与上述命令复核。*
