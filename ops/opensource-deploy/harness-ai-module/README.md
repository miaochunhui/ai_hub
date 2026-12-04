# harness-ai module

一句话用途：AIHub harness 深度调研页面的发布模块契约（页面源 + upstream registry fragment）。

用法：本模块由外部 opensource 发布系统读取；模块 `pages.source` 指向 `docs/opensource/ai/harness/index.html`，发布时以逐页 CAS 上传页面并登记 registry。模块版本与 registry 字段变更需同步 `projects/harness-ai.json`。

背景：AIHub 采用独立第三方平台仓维护内容与生成器，站点发布仍由 opensource 发布系统单写页面/index；本目录保证两侧字段可核对。
