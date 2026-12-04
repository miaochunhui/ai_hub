# harness-multilayer module

一句话用途：AIHub 主商业计划页与 harness 兼容页面的发布模块契约；旧 Multilayer 路径保留兼容页。

用法：本模块由外部 opensource 发布系统读取；`pages.source` 按相对路径指向 `docs/opensource/` 下的 aihub 与 harness 页面。发布时逐页 CAS 上传页面并登记 AIHub registry fragment；模块版本与 registry 字段变更需同步 `projects/harness-multilayer.json`。

背景：AIHub 取代旧 Multilayer 卡片但保留不可见 card id 以兼容站点发布守卫；旧 `harness/multilayer/index.html` 只做兼容跳转说明。
