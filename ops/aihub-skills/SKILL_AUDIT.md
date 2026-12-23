# Skill anti-memorization 审计（2026-12-23）

## 审计范围与方法

- 审计对象：`ops/aihub-skills/skills/` 下全部 6 个文件（4 个 global 原子 skill、1 个 domain checklists、1 个合并注入包 `pack.md`），均为英文纯原则/检查清单，共 61 行、8253 字节（`pack.md` 4266 字节）。
- 对照规则：`ops/aihub-skills/README.md`「反死记硬背约束」第 1–5 条。
- 检查方式：
  1. 全文逐行人工阅读，检查是否出现任务 ID、hidden 测试名/断言、具体数据值、逐题补丁或答案式步骤；
  2. 正则全文扫描 `log-summary`、`bugfix-N`、`feature-N`、`cli-tool-N`、`bank-A/B`、`hidden`、`assert`、`expected`、`fixture`、URL、反引号代码片段、两位以上数字、中文题号/题目字样；
  3. 检查 `pack.md` 与 4 个 global 文件 + `domains/checklists.md` 的内容一致性；
  4. 对每条 skill/domain checklist 做“删除具体任务名后是否仍成立”的可迁移性判定。
- 未读取、未引用任何 hidden 测试内容；未修改 `skills/` 下任何文件。

### 文件指纹（审计快照）

| 文件 | sha256 |
|---|---|
| `skills/global/01-contract-and-scope.md` | `5b398f25edba865e497dad9bfa65123f03ee0b163e1214dfe4d4bdd8efbb3522` |
| `skills/global/02-time-budget-and-batching.md` | `170bfbb763d24bad8237f2d5ece4c1228efd8c35149def196d52297b022e33ac` |
| `skills/global/03-edge-cases-and-contracts.md` | `2c1c8b5a1eb5d98fea2383f04bb31c673d2c956e6131f7edd25b2ac4181b9692` |
| `skills/global/04-verify-before-finish.md` | `5bf858be2d8147d16e7aae1bdd00fed21fff72aea662811afb5f709a2e699017` |
| `skills/domains/checklists.md` | `878bb4be53f57859d869af4b1e004161a2b325994f11550ef49636a7fc6bd51f` |
| `skills/pack.md` | `c720e6f1ace2f37717e6e3606768740e211a8e08a7ac247a616f9ecb44011169` |

## 总结论

- **结论：通过（PASS），低风险。必须删除的行：0；必须改写的行：0。**
- 未发现任务 ID（如 `log-summary`、`bugfix-03`、`feature-04`、`cli-tool-08` 或任何编号变体）、hidden 测试名、断言、期望输出、具体数据值、逐题补丁、文件路径答案或可当作答案抄写的语句。
- 命中的敏感词仅为**通用防护性表述**：`fixtures` / `protected files`（禁止修改）、`hidden checks`（禁止猜测）、`tests` / `visible tests`（按题面要求验证）、`stdout vs stderr`（CLI 通用检查维度）。它们均无具体对象、步骤或数值，不构成泄漏。
- `pack.md` 是原子 skill 的合并注入副本：除标题/说明行与压缩空行外，内容与 4 个 global 文件及 `domains/checklists.md` 一致，未额外混入题面/答案信息。后续若修改原子文件，需同步重建 `pack.md`（版本管理风险，不是泄漏风险）。

## 逐条 skill 评分与风险

评分维度：原则通用性（30）、无任务/答案泄漏（40）、可跨任务/跨 harness 迁移（20）、与 README 规则一致性（10），满分 100。

| Skill / 文件 | 得分 | 风险 | 判定与依据 |
|---|---:|---|---|
| `global/01-contract-and-scope.md` | 99 | 低 | 只要求先读题面/README/可见测试、最小改动、仅改允许路径、无第三方依赖、不猜 hidden。第 2 行对测试/fixture 的提及是禁止修改；第 5 行 `do not guess benchmark-specific hidden checks` 是防御性约束，未描述任何 hidden 内容。删除具体任务名后完全成立。 |
| `global/02-time-budget-and-batching.md` | 97 | 低 | 项目级时间盒、批量读取、局部重测、及时收尾，均为通用工作方法；无任务 ID、题名、数值上限或答案步骤。“When the required visible tests pass...”只依赖题面给定测试，不涉及 hidden。 |
| `global/03-edge-cases-and-contracts.md` | 95 | 低 | 列举通用边界类别（空/None/零/负、重复、Unicode/空白、错误输入、限制、顺序）、异常类型/返回值、输出格式精确匹配、确定性与 I/O。第 2 行“不擅自 normalize/strip/sort/reformat”是与具体题面无关的通用契约原则；虽与日志中观察到的格式/空白类失败方向相关，但未给出任何具体题号、输入值、期望输出或修法，属于方法提炼而非答案泄漏。 |
| `global/04-verify-before-finish.md` | 98 | 低 | 最终编辑后跑题面要求的可见测试、补充边界检查、检查 diff、失败追根因、不虚报测试、交付摘要。纯流程原则，无具体测试命令/断言/数据。 |
| `domains/checklists.md` | 96 | 低 | 8 个 domain 类别均为通用检查清单，类别名称来自 README 允许的通用域清单而非题号；不包含具体题名、隐藏测试名、断言、数据值或补丁。各条对任意同 domain 任务均可迁移（细项见下表）。 |
| `pack.md` | 98 | 低 | 注入合并包。首段显式声明“非任务答案、不要背题号/fixture/hidden checks、题面契约优先”；正文为上述通用原则与 domain 清单。与原子文件内容同步；无额外泄漏。 |

### `domains/checklists.md` 逐 domain 条目

| 条目 | 得分 | 风险 | 判定 |
|---|---:|---|---|
| algorithm | 97 | 低 | 边界/重复输入、稳定排序/tie-breaking、复杂度/确定性、示例+小规模对抗用例；无算法题名或具体值。 |
| data-structures | 97 | 低 | 不变量、空/单元素/上限、迭代器与变更语义、重复操作；均为通用不变量检查。 |
| bugfix | 98 | 低 | 先复现可见失败、修根因、保公共 API、验证异常行为、回归测试；未指向任何具体 bug/异常类型/文件。 |
| feature | 98 | 低 | 遵循 README/示例与默认值、精确输出格式、缺失/非法选项、改动范围受控；无题名、选项名或输出样例。 |
| migration | 97 | 低 | 保留旧行为与数据/配置兼容、默认值/非法输入、文档、新旧路径测试；通用迁移清单。 |
| config-migration | 97 | 低 | 解析/优先级/默认值/未知键/报错/round-trip、输出不含密钥、更新文档；通用配置迁移清单。 |
| data-processing | 96 | 低 | 空/畸形/编码/换行/精度/顺序、流式与内存、去重/聚合语义、确定性输出；只列检查维度，无数据样例或期望值。 |
| cli-tool | 96 | 低 | 参数解析、help/version、退出码、stdout vs stderr、缺参/非法参数、格式/大小写/分隔符、边界输入；均为 CLI 通用契约维度，无具体参数名/输出文本。 |

## 对照 README 反死记硬背约束

| 规则 | 结果 | 说明 |
|---|---|---|
| 1. 只写方法/原则/检查清单，不写题号、文件答案、hidden 测试名、具体断言、特定数据值或某题补丁 | 通过 | 全文无题号/文件名答案/测试名/断言/数值样例/补丁；仅通用类别词与防护性禁令。 |
| 2. 不反写“猜测 hidden”的具体修法 | 通过 | 无 hidden 修法、无隐藏失败信息回写；仅提醒回到 README/示例与契约，不猜 hidden。 |
| 3. 可跨任务/跨 harness 复述为一般方法；删任务名后仍成立 | 通过 | 每条均可脱离具体任务复述；无专有任务标识。 |
| 4. held-out 验证与 in-sample 风险披露 | 不适用（非 skill 文本内容） | 属实验设计规范，由 `README.md`/实验产物负责；本审计只确认 skill 文本未声称实验结论或泄露 in-sample 题内容。 |
| 5. 可开关/版本化/记录 sha256；不改任务/题库/verifier/模型/cap | 通过（文本层面） | 本审计记录了当前文件 sha256；skill 文本不要求修改任务/题库/verifier/模型/cap，也不含 harness 篡改指令。 |

## 必须删除 / 改写的具体行

**无。** 6 个文件均未发现需要删除或改写的行；不建议为“消除敏感词”而改写以下防御性行，因为它们不含具体泄漏，且是反死记硬背/防作弊约束本身：

- `skills/global/01-contract-and-scope.md:3,5` 与 `skills/pack.md:2,6,8`：`fixtures` / `hidden checks` 出现在“禁止修改/禁止猜测”的语境，非泄漏。
- `skills/pack.md:2`：显式反背题声明，属预期防护文本。
- `skills/global/03-edge-cases-and-contracts.md:2-3`：通用格式/归一化原则，无具体值/题号/断言，风险为低；仅需在未来从日志再蒸馏时避免加入具体失败样例或期望输出。

## 复核建议（非阻塞）

1. 保持 `skills/pack.md` 与原子文件同步：任何对 `global/*.md` 或 `domains/checklists.md` 的后续修改都应重新生成 `pack.md`，并在实验 run 的 `skill_sha256` 中记录注入时的实际哈希。
2. 后续扩展 domain 条目时继续只写“检查维度”，不加入具体题名、输入样例、期望输出、断言片段或从 hidden 失败信息反推的修法。
3. 本审计只评估 `ops/aihub-skills/skills/`；仓库根目录下的 `skills-manifest.json` / `SKILLS.sha256` 是外部 vendor skill 归档清单（与注入包无关），未纳入此次反背题判定。
