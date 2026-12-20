# harness-multilayer module

一句话用途：AIHub 主商业计划页（`aihub/index.html`）及其详细子页（`aihub/strategy|competitive|architecture|business|governance|handoff/index.html`）的发布模块契约；`harness/*` 预览壳页只用于本地校验，不在本发布模块内。

用法：本模块由外部 opensource 发布系统读取；`pages.source` 指向 `docs/opensource/aihub/index.html` 及 129 个详细子页（AIHub 共 130 页：1 个总览 + 7 个一级子页及其全部详细子页，所有页面均经 Chrome print-to-PDF 实测 ≤2 页 A4；竞品分析为 1 导读 + 27 子页；含 DSH 评测基线（首版）、SOTA Benchmark/质量标准与 30 分钟快速基准）。发布时逐页 CAS 上传页面并登记 AIHub registry fragment；模块版本与 registry 字段变更需同步 `projects/harness-multilayer.json`。

背景：AIHub 取代旧 Multilayer 卡片但保留不可见 card id 以兼容站点发布守卫。`docs/opensource/harness/`、`model-compare.html` 等最小壳页只用于本地链接校验与静态预览，不是线上生产内容，不进入发布模块。
