---
title: AIHub 详细：参考架构与产品 · 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码或 UI 复用；A
lead: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
description: 表 5：关键组件选型、控制面产品映射与替代方案（口径：2026-12-05 公开资料评估；证据等级 A/B/N 就近标注，同一格内不同断言可分别取等级；产品机制只作借鉴，不代表代码
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 5（续）**

| 组件或产品 | 决策 | 采用或借鉴（证据） | 不照抄与反向设计 | 验证重点与退出控制 |
| --- | --- | --- | --- | --- |
| 可观测 | 采用加自建治理层 | OTel GenAI 与 OpenInference 双映射；Langfuse 或 Opik 可自托管（B；[Langfuse 价格](https://langfuse.com/pricing)）；OTel 语义约定覆盖 GenAI 客户端与 MCP（A/B；[规范](https://opentelemetry.io/docs/specs/semconv/gen-ai/)） | 不把 trace UI 当唯一数据源；调试日志不当合规审计；GenAI 语义约定仍为 Development | 字段版本化、可导出、可替换后端；prompt 隐私与脱敏；trace join 与签名证据回归 |
| 评测执行 | 采用组合工具 | Promptfoo、DeepEval、Inspect AI 支持声明式评测、CI、红队与 scorer（B；[Promptfoo](https://www.promptfoo.dev/)、[Inspect](https://inspect.aisi.org.uk/)） | 不让单一被并购或闭源平台决定结果；公开方法与付费结果分离 | judge 校准、数据污染、工具依赖漂移、复现包与置信区间；结果格式统一 |
| 批处理、GPU 与推理端点 | 只做外部端点兼容，不交付调度器与推理内核 | 客户已有 Kueue、Argo、Ray、vLLM、SGLang、MindIE 等作为外部端点；AIHub 只登记端点与兼容性（N，产品边界） | 不作为 AIHub 交付项，不承诺抢占、吞吐或集群升级 | 端点故障隔离与回放；不纳入 AIHub 发布范围 |
| 模型生态与注册 | 采用解析与双源，自建 canonical registry | Transformers 提供模型定义与聊天模板接口（B；[仓库](https://github.com/huggingface/transformers)）；Safetensors 避免 pickle 执行风险（B；[仓库](https://github.com/huggingface/safetensors)）；HF 与 ModelScope 双源 | 目录不是治理层；不依赖单一 Hub；被收购或平台整合风险需监控 | 来源白名单、哈希、许可双源核验、仿冒仓库阻断、闭源 API 无权重哈希标不适用 |
| 策略与合规 | 采用加自建映射 | OPA、OSCAL、compliance-trestle、Cloud Custodian、OpenSCAP（A/B；[OSCAL](https://pages.nist.gov/OSCAL/)、[OPA](https://github.com/open-policy-agent/opa)） | 不替代审计机构、3PAO 或律师事务所；策略即代码不等于合规结论 | 规则版本固定、策略测试、例外到期、控制映射与证据包；外部审计结论单独出具 |
| 供应链与许可 | 采用 | Syft、Trivy、ScanCode、cosign、SLSA、SPDX 与 CycloneDX（B；[Sigstore](https://docs.sigstore.dev/about/overview/)、[SLSA](https://slsa.dev/spec/v1.1/levels)、[CycloneDX](https://cyclonedx.org/specification/overview/)） | 签名只证明来源与完整性，不证无害或不侵权；专有目录 CI 隔离；第三方许可逐项目分类 | 五层许可元数据、来源固定与声明保留检查、漏洞 SLA、VEX 例外、人工法务确认；许可名称与原文链接见表 17，不把公开可访问当授权 |
