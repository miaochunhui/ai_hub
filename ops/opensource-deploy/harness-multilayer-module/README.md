# harness-multilayer module

一句话用途：AIHub 主商业计划页（`aihub/index.html`）的发布模块契约；`harness/*` 预览壳页只用于本地校验，不在本发布模块内。

用法：本模块由外部 opensource 发布系统读取；`pages.source` 仅指向 `docs/opensource/aihub/index.html`。发布时逐页 CAS 上传页面并登记 AIHub registry fragment；模块版本与 registry 字段变更需同步 `projects/harness-multilayer.json`。

背景：AIHub 取代旧 Multilayer 卡片但保留不可见 card id 以兼容站点发布守卫。`docs/opensource/harness/`、`model-compare.html` 等最小壳页只用于本地链接校验与静态预览，不是线上生产内容，不进入发布模块。
