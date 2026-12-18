---
title: AIHub 详细：竞品分析 · 许可与成熟度
lead: 四个控制面产品的许可、官方文件、公开价格与版本线索（7.4）。
description: 四产品许可、价格与成熟度（7.4）。
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../../index.html) · [竞品分析](../../index.html)

[返回四产品总览](../index.html) · [竞品分析](../../index.html)

### 7.4 许可、价格与成熟度

**许可名称与官方文件（事实摘要，不是法律意见）。** 官方 LICENSE 显示：Orca 为 MIT（版权行 Lovecast Inc.）；T3 Code 为 MIT 源码，另有独立 TRADEMARK.md；Multica 为 Multica License（LICENSE 原文含 Apache-2.0 文本与附加条款）；Paperclip 为 MIT，LICENSE 版权行为 2025 Paperclip AI，与 README/Terms 使用的 Paperclip Labs, Inc. 名称不同。server/ee/LICENSE 是占位文本（MUL-9421），packages/ee/LICENSE 本轮未读取；权利、商标、托管、嵌入与再分发条件以官方原文、合同及法务意见为准，公开可访问不等于授权，本页不复制未明确授权代码、UI 或 EE。

**官方文件入口。** [T3 Terms](https://t3.codes/terms-of-service)、[Orca Terms](https://orca.dev/terms)、[Paperclip Terms](https://paperclip.ing/terms/)、[Orca LICENSE](https://github.com/stablyai/orca/blob/v1.4.290/LICENSE)、[T3 LICENSE](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/LICENSE)、[T3 TRADEMARK](https://github.com/pingdotgg/t3code/blob/31d0c2fb51335ffd52a1d36fb2c1c6f3e4d404ea/TRADEMARK.md)、[Multica LICENSE](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/LICENSE)、[Multica server/ee 占位](https://github.com/multica-ai/multica/blob/dc72cd3d831ce8348d38f0d42db7fe4ab1fef7a5/server/ee/LICENSE)、[Paperclip README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md)、[Paperclip LICENSE](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/LICENSE)。

**四家没有公开价格数字（访问日观察，N）。** Orca 的 pricing 页面访问日没有公开价格内容，Enterprise 联系销售；T3 Code 的服务条款未见公开订阅价格数字，provider 与云费用另计；Multica 的 pricing 页面是无价格内容的 soft-404，商业许可另行沟通；Paperclip 官方 [README](https://github.com/paperclipai/paperclip/blob/c5a705ce9282fdbc99244ff7c0b68aca3f82a9ed/README.md) 自述自托管且无需账号，Cloud 为 waitlist，访问日没有公开定价。表 15 与表 17 只用“无公开数字”和来源性质，不把 Contact、waitlist 或商业许可报价当订阅价，也不拿第三方宣传反推价格。

**成熟度只描述可复核线索，不排质量名次。** Orca tag v1.4.290（Remote beta、Cloud VM experimental，SOC 2 Readiness 自述不是认证）；T3 npm stable 0.1.13、nightly 0.1.14 系列，Labs、[迁移](https://t3.codes/docs/thread-migration.md)与预览能力并存，用户数自述不作为证据；Multica v0.14.1，root package.json 0.2.0 与发布 tag 口径不同，standalone bridge 为 PoC/单实例非 HA、managed connection 为独立模式，官方 provider 列表含 DeepSeek Harness 但需 profile 与未上公共 npm 的 runtime bundle（供应链待评估）；Paperclip stable v2026.1202.0，canary/nightly 快速推进，企业 SSO/MFA/SCIM 在当前文档中未见（A/B/N）。四仓库精确 star/发布时间、运行时性能与安全测试本轮未复核，没有独立 benchmark，不据此排序。

**表 17 见：** [许可、公开价格、版本成熟度与 AIHub 关系（表 17）](./table/index.html)。
