---
title: AIHub 详细：开源、合规与附录 · 10.1 开源边界、入站许可与模型权利（续）
lead: 10.1 开源边界、入站许可与模型权利（续）
description: 10.1 开源边界、入站许可与模型权利（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**模型与数据许可门。** 每个模型 revision 必须形成代码、权重、数据、API 服务条款与 AUP 五份证据和权利结论；默认只读链接上游元数据，不在 AIHub 存储或镜像权重，除非许可明确允许托管与再分发并记录归属、NOTICE 与用途限制。模型上架、微调、量化转换、离线包、镜像、OEM 与白标分别审批；AUP 与归属要求必须通过 API 条款、下载页与模型卡向客户传递并可执行下架。旧版 Gemma 受 Terms 与禁止用途政策约束，Gemma 4 已改为 Apache-2.0，需按 checkpoint 区分 [来源](https://gemma.ai/resources/terms.md)[来源](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html)；Llama 4 为自定义社区许可并含月活阈值与归属要求 [来源](https://dev.meta.ai/llama/llama4/license)；Mistral MNPL 为非商业许可，默认阻断商业托管与再分发 [来源](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/)；MiniCPM 历史权重存在社区许可与登记要求，逐版本核验 [来源](https://openbmb.cn/docs/models/minicpm-v/)；Qwen 权重按模型卡 Apache-2.0，但仓库与模型卡字段需双源核对 [来源](https://github.com/QwenLM/Qwen3.8)；GLM 代码与权重许可分离，按模型卡处理 [来源](https://modelscope.cn/api/v1/models/ZhipuAI/GLM-5)；DeepSeek 从官方来源与模型卡核验，阻断仿冒仓库投毒 [来源](https://api-docs.deepseek.com/news/news250325/)。数据集、基准题目和镜像的许可与门控条款单独归档；ODbL、OpenRAIL、非商业研究许可等逐案评审；不得把训练数据许可当作输出或权重许可，也不得把开放权重称为 OSI 开源。

### 表 21：开源、许可、治理与 IP 策略（口径：AIHub 政策承诺，2026-12-04 设定；法律结论需外部律师复核）

| 领域 | 政策与承诺 | 覆盖资产 | 证据与工具 | 决策主体 |
| --- | --- | --- | --- | --- |
| 开源核心 | Apache-2.0，发布版本不撤回首度许可；安全补丁持续开放 | 协议、schema、SDK、适配器、评测运行器、基础网关与沙箱接口 | LICENSE、NOTICE、来源记录、发布签名 | 董事会与 TSC |
| 商业模块 | 独立目录与许可证，clean-room 隔离；不复制受限代码或社区贡献 | SSO、SCIM、审计保留、合规包、主权包、HA 与托管运维 | 商业许可文本、来源扫描、功能边界清单 | 产品与法务 |
| 文档与示例 | AIHub 自有文档 CC BY 4.0；第三方规范文本保留原许可与归属声明，不统一改标；代码示例 Apache-2.0 | 文档、教程、示例代码 | 许可标注、归属与 NOTICE | 开源办公室 |
| 入站贡献 | DCO 签名，当前不使用 CLA；贡献者保留版权；CLA 决策书面化 | 社区代码与文档 | DCO 检查、来源追溯、贡献者同意记录 | 维护者与法务 |
| 许可白名单 | MIT、BSD、Apache、ISC、CC0、CC-BY-4.0 文档允许；MPL-2.0 未修改作为独立进程或动态链接允许，修改文件履行文件级 copyleft 并由 CI 检查；静态组合、嵌入、修改后分发、LGPL、EPL 逐案法务评审；CC-BY-SA、ODbL、OpenRAIL、非商业研究许可逐案 | 软件依赖、容器、文档 | ORT、ScanCode、Syft、Dependency-Track、CI 文件级门禁 | 开源办公室与法务 |
