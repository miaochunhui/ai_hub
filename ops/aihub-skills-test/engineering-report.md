# AIHub 技能归档评估报告：addyosmani / anthropics / wshobson

- 评估日期：2026-12-20
- 工作目录：`/hf3fs-jd/data/tmp/aihub-skills-test-20261220/workers2/skill-engineering-v2`（归档仅解包到 `./extract/`，未改动源目录）
- 评估对象：`/home/mch/aihub-vendor/skills/` 下 3 个归档（只读 SOURCE.json、技能清单、抽样 SKILL.md/README/LICENSE/evals）
- 方法：按 `SOURCE.json` 核对 commit/归档大小；解包统计全部 `SKILL.md` 的 frontmatter、行数、资源子目录、关键词；抽查约 15 份 SKILL.md 正文、3 份 README、LICENSE、evals/CI 配置，并对照 DSH `docs/subsystems/skills.md` 检查本地技能加载契约。

## 1. 总览（commit / license / 技能数）

| 仓库 | commit | License | SKILL.md 数 | 目录布局 | 归档/解包 |
|---|---|---|---|---|---|
| addyosmani-agent-skills | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT（根 `LICENSE`，Copyright 2025 Addy Osmani；无逐技能 license） | 26 | `skills/<name>/SKILL.md`（1 层） | 0.5 MB / 1.5 MB |
| anthropics-skills | `c82f95bc9d46711013adb11f692bcd915f559ce0` | Apache-2.0（逐技能 `LICENSE.txt`；19 个技能中 18 个有，`doc-coauthoring` 缺；frontmatter `license` 字段 17/19，`doc-coauthoring` 与 `skill-creator` 未写；根 `THIRD_PARTY_NOTICES.md` 覆盖捆绑第三方；`template` 无 license 文件。README 称 "Many skills ... Apache 2.0"） | 20（19 技能 + `template/SKILL.md`，name 为 `template-skill`） | `skills/<name>/SKILL.md`（1 层） | 4.3 MB / 13 MB |
| wshobson-agents | `ec7a90c03fcb6a453bf79e14de611b23d04c1c53` | MIT（根 `LICENSE`，Copyright 2024 Seth Hobson；无逐技能 license） | 186（分布在 94 个 plugin 中，92 本地 + 2 外部） | `plugins/<plugin>/skills/<name>/SKILL.md`（2 层，非递归不可直接发现） | 2.5 MB / 8.5 MB |

补充规模数据：

| 仓库 | 正文行数 min/中位/max | 带 `references/` | 带 `scripts/` | 带 `assets/` | frontmatter 字段 | description >500 字符 |
|---|---|---|---|---|---|---|
| addy | 133 / 307 / 403 | 16 | 3 | 0 | 仅 `name`,`description` | 6 / 26 |
| anthropics | 32 / 147 / 640 | 1（skill-creator） | 8（docx/pdf/pptx/xlsx/mcp-builder/skill-creator/webapp-testing/web-artifacts-builder） | 1 | `name`,`description`(+`license` 17) | 3 / 20（docx 837、pptx 740、xlsx 952） |
| wshobson | 26 / 156 / 810 | 162 | 3 | 8 | `name`,`description`(+`version` 14，`license` 2，`metadata` 2) | 6 / 186 |

- 三库合计 232 个 SKILL.md，**name 全部符合 DSH kebab-case 正则 `^[a-z0-9]+(?:-[a-z0-9]+)*$`，三库之间无重名**。
- addy 另有 10 个 slash commands、`.claude-plugin`/`.codex-plugin`/`.gemini`/`.opencode` 适配、CI 校验脚本（`scripts/validate-*.js`）；anthropics 另有 `spec/`（Agent Skills 规范）与 `template/`；wshobson 另有 199 agents、103 commands、`.cursor` 规则、`tools/adapters/`（多 harness 生成器）、`plugin-eval` 静态评分器。

## 2. 五维评分（1–5；前四维越高越好，**风险维越高越危险**）

| 维度 | addy | anthropics | wshobson | 依据摘要 |
|---|---|---|---|---|
| 清晰度 | **5** | **4** | **3** | addy 26 篇结构统一、均含 Overview/When to Use/步骤/反模式，描述带触发词；anthropics 有官方规范与模板但长短悬殊（32–640 行），skill-creator 偏对话式、篇幅长；wshobson 186 篇质量方差大（自评 structural_completeness 均值仅 0.49，median composite 71.5/100，5 个 no_badge） |
| 可执行性 | **4** | **5** | **4** | anthropics 文档四件套与 mcp-builder/webapp-testing 带生产级脚本、决策树、helper，可直接执行；addy 步骤/示例/清单具体且强制先探测仓库工具链，3 个脚本；wshobson 模板/命令/清单丰富，但多数是模式库而非可运行流程，仅 3 个脚本 |
| 验证闭环 | **5** | **4** | **3** | addy 三层 evals（结构 CI 校验、触发/路由 TF-IDF、行为 `expectations[]`）+ 26 个 eval case + TDD/质量门；anthropics skill-creator 内建 eval 迭代与 benchmark，webapp-testing 可验证 UI；wshobson 有 Makefile `validate STRICT=1`、183 条 static scorecard，但官方注明 LLM judge/Monte Carlo 未对人标验证，无逐技能行为用例 |
| 可移植性 | **4** | **3** | **4** | addy 基本 agent 无关（先发现仓库命令、示例 TS 仅示意），但 commands/plugins 以 Claude Code 为主；anthropics 严格遵循 Agent Skills 规范、bundle 自包含，但文案与脚本偏 Claude 产品（Claude API/claude.ai/Claude Code/brand），脚本依赖 Python 包；wshobson 自研多 harness adapter（plugin-eval harness_portability 均值 0.99），但需展平两层目录，hooks/Cedar/Ed25519 为 Claude Code 专属 |
| 风险（越高越危险） | **2** | **2** | **4** | addy：MIT、无 hook/凭证、纯工程流程，风险低；anthropics：官方、Apache-2.0 为主，但捆绑第三方代码/字体（THIRD_PARTY_NOTICES）、`doc-coauthoring` 缺 license 文件、脚本需执行依赖；wshobson：MIT 但含拦截 Bash 的 hook（`block-no-verify-hook`）、Cedar/Ed25519 策略与审计（`protect-mcp-setup`、`review-agent-setup`、`signed-audit-trails-recipe`）、逆向/内存取证、DeFi/合约、PCI/支付、HR 法律合同、`--no-verify` 绕过等敏感面，且有付费 "Verified" 分层 |
| **风险调整总分**（前四维 + (6−风险)） | **22 / 25** | **20 / 25** | **16 / 25** | 计算：addy 5+4+5+4+4=22；anthropics 4+5+4+3+4=20；wshobson 3+4+3+4+2=16 |

## 3. 最有价值 Top Skills（10 个）

| # | 仓库 | 技能名 | 用途 | 适用任务 |
|---|---|---|---|---|
| 1 | addy | `test-driven-development` | 红-绿-重构 TDD：先写失败测试、最小实现、再重构；含 bug 复现 Prove-It 模式，要求先发现仓库自身测试命令 | 实现新逻辑、修 bug、改行为、补测试（即使请求未提测试） |
| 2 | addy | `code-review-and-quality` | 合并前五轴评审（正确性/可读性/架构/安全/性能）+ 质量门与审批标准 | PR/diff 评审、自审、审其他 agent 产出、重构后复查 |
| 3 | addy | `planning-and-task-breakdown` | 把 spec 拆成有序、可单次验证、带验收标准的小任务，建依赖图，支持并行 | 大需求启动、任务过大/模糊、跨 agent 并行规划 |
| 4 | addy | `debugging-and-error-recovery` | 系统化根因调试：复现→假设→证据→修复→回归验证，避免盲改 | 测试失败、构建报错、行为不符预期、回归排查 |
| 5 | anthropics | `skill-creator` | 从零创建/修改 skill，生成测试 prompts、量化 eval、触发描述优化与 eval-viewer 基准（含 scripts/assets/references） | 为 AIHub/DSH 编写新技能、评测并迭代技能质量 |
| 6 | anthropics | `mcp-builder` | 高质 MCP server 四阶段流程（调研→设计→实现→验证），覆盖 Python FastMCP 与 Node/TS SDK，含评估脚本 | 集成外部 API/服务、开发 MCP 工具与工具描述 |
| 7 | anthropics | `webapp-testing` | Playwright 驱动本地 web app 测试，`with_server.py` 管服务生命周期，含静态/动态决策树、截图与浏览器日志 | 前端功能验证、UI 调试、本地起服务做端到端检查 |
| 8 | wshobson | `multi-reviewer-patterns` | 多维度并行评审：维度分配表、发现去重、严重级校准、合并报告 | 用 DSH Agent Teams 组织多评审员、汇总多路 review 结果 |
| 9 | wshobson | `parallel-debugging` | ACH 竞争假设法：按 6 类失效模式生成假设、并行取证、根因仲裁，降低确认偏误 | 多因 bug、跨模块故障、常规调试未定位的问题 |
| 10 | wshobson | `task-coordination-strategies` | 任务分解、依赖图（blockedBy/blocks，与 DSH 共享任务板语义一致）、任务描述与验收标准、负载/关键路径监控 | DSH Agent Teams 拆分与分派任务、管理依赖、监控进度 |

备选/二线：addy `spec-driven-development`、`using-agent-skills`、`context-engineering`、`incremental-implementation`；anthropics `docx`/`pdf`/`pptx`/`xlsx`（生产级文档处理，但需装依赖）、`frontend-design`；wshobson `python-testing-patterns`、`javascript-testing-patterns`、`e2e-testing-patterns`、`code-review-excellence`、`architecture-decision-records`、`sql-optimization-patterns`、`team-composition-patterns`、`llm-evaluation`。

## 4. 与 DSH 的兼容性

依据 DSH `docs/subsystems/skills.md`（v0.3.0-rc.4）：本地 provider 扫描顺序 `.dsh/skills`（100）→ `.agents/skills`（200）→ `customSkillDirs`（300）→ `<dshHome>/skills`（400）→ `<agentsHome>/skills`（500）→ `bundledSkillDir`；接受目录包 `<name>/SKILL.md` 或扁平 `<name>.md`，**不支持递归 `**/SKILL.md`**。模型 catalog 仅注入 `name` + `description`（默认截断 500 字符），会话开始及目录变化时重发；可选读取 `when-to-use`、`disable-model-invocation`、`user-invocable`；`references/scripts/assets` 通过 `resourceBase` 相对解析。

| 项 | 结论 |
|---|---|
| 命名 | ✅ 232 个技能名全部合法 kebab-case，三库无重名；并列安装不会因非法名失败 |
| 目录布局 | addy、anthropics：`skills/<name>/` 直接拷入 `.dsh/skills/<name>/`（保留整个 bundle）即可；⚠️ wshobson：`plugins/<plugin>/skills/<name>/` 是两层嵌套，**必须展平**为 `.dsh/skills/<name>/`，否则完全不可见 |
| frontmatter | ✅ 三库均以 `name`+`description` 开头，额外 `license`/`version`/`metadata` 字段无碍；无 `when-to-use`/`disable-model-invocation`/`user-invocable`，可按需在导入时补充 |
| 描述长度 | ⚠️ 共 15 个技能 description >500 字符（addy 6、anthropics 3、wshobson 6，最长 xlsx 952），DSH catalog 会截断，可能损害路由/触发；导入时应精简到 ≤500，保留触发词 |
| 资源/脚本 | addy 16 个 `references/`、3 个 `scripts/` 相对链接可在 bundle 内工作；anthropics 8 个技能带脚本（docx/pdf/pptx/xlsx 依赖 python-docx/openpyxl/pypdf 等，webapp-testing 依赖 Playwright，`skill-creator` 依赖其 scripts+assets），DSH 执行环境需预装依赖并允许运行；wshobson 162 个 `references/` 需随 bundle 复制，3 个脚本少而轻 |
| 命令/插件/hooks/agents | ❌ 三库的 Claude Code 插件市场、slash commands、`.claude-plugin`、`.gemini`/`.codex-plugin`、wshobson 的 agents/commands/Cursor 规则、`PreToolUse` hooks、Cedar/Ed25519 均**不是 DSH 技能**，只有 SKILL.md bundle 可移植；hook 类技能在 DSH 中无对应执行机制，按原文执行会失效或误导 |
| 安装器 | `npx skills add ...` 宣称支持 70+ agent，但未确认 DSH 目标；建议手动复制/脚本化展平到 `.dsh/skills` 或配置 `customSkillDirs`，并保留 LICENSE/NOTICE |
| 数量/上下文负载 | ⚠️ DSH 会把所有 model-invocable 技能名+描述注入每个会话并在变更时重发。232 个全装会造成 catalog 膨胀、路由互抢与 token 浪费；应**精选 15–30 个**，长尾/敏感技能设 `disable-model-invocation: true`（仅用户显式调用）或干脆不装 |

## 5. 采用顺序与风险

### 采用顺序（建议）

1. **P0 — 先落 addy 全集/核心 16 个**（MIT、风险最低、结构与 evals 最完整、1 层布局直接可用）。优先装 §3 的 1–4，加 `spec-driven-development`、`incremental-implementation`、`using-agent-skills`、`context-engineering`、`security-and-hardening`；同步跑一次路由抽检（其自带 `evals/cases` 可改造为 DSH 触发测试集）。
2. **P1 — anthropics 选 7 个**：`skill-creator`、`mcp-builder`、`webapp-testing`、`docx`、`pdf`、`pptx`、`xlsx`。先装前 3 个（纯技能+少量脚本，需 Playwright/Python 依赖）；文档四件套按需启用并预装 Python 依赖、确认沙箱可执行脚本。跳过 `template`；`brand-guidelines`/`internal-comms`/`academy-guide`/`discernment-nudge` 为 Anthropic 内部/品牌/教学向，可不装；`doc-coauthoring` 因缺 LICENSE.txt 暂缓或补 Apache-2.0 声明。
3. **P2 — wshobson 只取精选 15–25 个**：先 `agent-teams` 6 个（与 DSH 多 agent 最契合，补 `team-composition-patterns`/`team-communication-protocols`），再 `developer-essentials` 精选（`e2e-testing-patterns`、`error-handling-patterns`、`git-advanced-workflows`、`sql-optimization-patterns`）、`python-development` 精选（`python-testing-patterns`、`python-anti-patterns`）、`documentation-generation`（`architecture-decision-records`、`openapi-spec-generation`）、`llm-application-dev`（`rag-implementation`、`llm-evaluation`）。导入时写脚本展平目录、精简 >500 字符描述、核对 license 头。
4. **P3 — 建立准入清单与回归**：为全部导入技能生成 manifest（source repo/commit/license/原路径）；标注 `disable-model-invocation`；用 DSH `skill` 工具抽测触发与资源解析；把 wshobson `plugin-eval` 或 addy 的 3 层 evals 思路用于新增技能准入门禁。

### 风险登记

| 风险 | 等级 | 具体表现 | 缓解 |
|---|---|---|---|
| 敏感/双用途技能 | 高（wshobson） | `block-no-verify-hook`（拦截并改 `.claude/settings.json`/Bash 命令）、`protect-mcp-setup`、`review-agent-setup`、`signed-audit-trails-recipe`（Cedar/Ed25519 部署）、`anti-reversing-techniques`/`memory-forensics`/`binary-analysis-patterns`、`defi-protocol-templates`（含 flash loan）、`pci-compliance`、`hr-legal-compliance`、`hermes-tweet`/`superself`/`brand-landingpage`/`social-publishing` | 默认排除；如需安装，绝不执行其 hook/策略安装步骤，并设 `disable-model-invocation: true` 仅人工审阅后调用 |
| Claude Code 专属指令失效 | 中 | 三库均提及 Claude Code/slash command/plugin/MCP/`Task`/`AskUserQuestion`/`WebSearch`/subagent；wshobson 20 篇提 hook、18 篇提 plugin，addy 4 篇提 Claude Code | 导入前做一遍 DSH 适配替换（工具名、无 slash command、无 hook）；无法适配者不纳入默认 catalog |
| 描述截断/路由互抢 | 中 | 15 篇 >500 字符；232 篇全装导致 catalog 膨胀、近义技能（如 addy `code-review-and-quality` vs wshobson `code-review-excellence`，两套 accessibility、两套 debugging）互相竞争 | 只保留 15–30 个；description 精简到 ≤500 并保留正向触发短语；同类保留一个 |
| 脚本/供应链与权限 | 中 | anthropics 脚本需 Python/Playwright 依赖与网络；wshobson hooks 会执行 shell；DSH 的 `danger-full-access` 策略下误执行风险高 | 只安装审核过的 bundle；锁定依赖；脚本先 `--help`/读源码再运行；不上未审 hook |
| License/归属 | 中低 | addy/wshobson MIT 需保留版权与许可声明；anthropics 逐技能 Apache-2.0（18/19 有 LICENSE.txt），`doc-coauthoring` 缺 LICENSE.txt、`skill-creator` frontmatter 未写 license（但目录内有 LICENSE.txt），`THIRD_PARTY_NOTICES.md` 含大量捆绑第三方（imageio、字体、OOXML schema 等） | 复制 bundle 时保留 LICENSE/NOTICE；缺 license 件暂缓；内部再分发前复核第三方清单 |
| 质量方差/营销偏差 | 中 | wshobson 183 条自评中 65 bronze + 5 no badge，structural_completeness 均值 0.49；README 明示 LLM judge 未与人标对齐，且 "Verified" 为维护者公司的付费产品 | 不把 badge 当质量担保；用实际任务抽测；优先选有 references/检查清单、可验证产出的技能 |
| 写文件/改项目副作用 | 中低 | addy `planning-and-task-breakdown` 产出 `tasks/plan.md`/`todo.md`，wshobson `scan` 生成 `project-doc.md`/`AGENTS.md`，`superself` 写 AGENTS.md/CLAUDE.md 标记块，`file-conversion` 本地转换文件 | 在隔离工作区启用；预审「Output Files」段；对会改 AGENTS.md/CLAUDE.md 的技能设人工确认 |

### 一句话结论

**addy 先全量（核心 16）→ anthropics 取 skill-creator/mcp-builder/webapp-testing/文档四件套 → wshobson 仅展平精选 agent-teams + developer/python 少数技能；敏感 hook/逆向/金融/法务与 Claude Code 专属技能默认排除。** 三库均为宽松许可、名称合规、bundle 结构可移植，主要工程成本在 wshobson 目录展平、15 篇超长描述裁剪、Claude 专属指令适配，以及 DSH catalog 的技能数量控制。
