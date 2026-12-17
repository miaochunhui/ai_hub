# 发布契约

本仓库是 AIHub 页面内容与生成器的独立真源快照。

## 生成页面

`docs/opensource/aihub/index.html`（2 页 A4 总览）及其五个详细子页 `strategy`、`architecture`、`business`、`governance`、`handoff`，以及 `docs/opensource/ai/harness/index.html`、`docs/opensource/ai/model/index.html` 由
`ops/opensource-deploy/gen_ai_pages.py` 生成，禁止手改 HTML。站点壳页用于本地链接校验与静态预览，不进入发布模块：

- `docs/opensource/index.html`：AI 板块入口最小壳页（`gen_shell_pages.py` 生成）
- `docs/opensource/harness/`、`docs/opensource/model-compare.html`：AI 页本地链接所需最小壳页
- `docs/opensource/harness/multilayer/index.html`：Multilayer 旧路径提示页

## 发布模块

`ops/opensource-deploy/` 下三个模块声明生产页面源与上游 registry fragment：

| module | 页面 | group |
|---|---|---|
| harness-ai | ai/harness/index.html | ai-harness |
| model-ai | ai/model/index.html | model |
| harness-multilayer | aihub/index.html + aihub/{strategy,architecture,business,governance,handoff}/index.html | aihub |

模块 `registry` 字段与 `projects/` 中的对应字段必须保持一致；页面 source 相对模块目录指向 `docs/opensource/`。发布由外部 opensource 发布系统执行：模块发布（逐页 CAS）→ 共享 index composer 单写首页。不要在 GitHub 镜像上直接编辑或发布站点。

## 内容检查

生成器内置：

- 外部链接只允许 https，拒绝私有路径（含 URL 归一后的 `../`、百分号编码）、内部 docs 区路径、危险 scheme
- 本地链接目标存在性与锚点校验、根目录逃逸拒绝
- 原始 HTML 禁止、无外部资源、表格/标题 ID、TOC、移动端换行
- front matter 长度/格式、输入大小上限
- `--selftest` 合成夹具与 `--check` 字节一致性

发布前应运行 `--selftest` 与 `--check`，再用模块发布契约提交到 opensource 发布系统。
