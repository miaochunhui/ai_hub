---
title: AIHub 详细：开源、合规与附录 · 10 开源战略、许可、治理与知识产权
lead: 10 开源战略、许可、治理与知识产权
description: 10 开源战略、许可、治理与知识产权
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

## 10 开源战略、许可、治理与知识产权

### 10.1 开源边界、入站许可与模型权利

AIHub 采用“可信开源核心加独立商业模块”的结构。核心协议、能力护照 schema、适配器 SDK、评测运行器、基础网关控制、沙箱策略接口与 OTel 导出采用 Apache-2.0；已发布版本保持 Apache-2.0，不改为源码可用许可，不撤回安全补丁。企业身份、SCIM、审计长期保留、策略包、合规证据包、主权离线包、HA 集群管理与托管运维属于商业模块，采用单独商业许可；商业模块从接口规范独立实现并保留 clean-room 记录，不复制社区或第三方受限代码。文档与示例采用 CC BY 4.0，代码示例采用 Apache-2.0 [来源](https://creativecommons.org/licenses/by/4.0/)；规范文本鼓励实现与互操作，但名称与徽章不代表法定认证。

**入站许可政策。** MIT、BSD-2、BSD-3、Apache-2.0、ISC、CC0 允许进入核心；Apache-2.0 同时作为自研出站首选，包含明示专利授权且不授予商标 [来源](https://opensource.org/license/apache-2-0)。MPL-2.0 默认允许作为独立进程或动态链接使用；修改的 MPL 文件须保留并公开修改文件、履行文件级 copyleft，并由 CI 检查；静态组合、嵌入或修改后分发须法务评审。LGPL、GPL、AGPL、EPL 逐案法务审查；不得把独立进程、动态链接或网络隔离当作自动免责，GPL 衍生作品与 AGPL 网络源码义务取决于具体链接、修改与分发方式 [来源](https://opensource.org/license/agpl-v3)。LGPL 例外（含 OpenSCAP 等）必须有 owner、到期日、动态链接与可替换方案、源码与 NOTICE 义务和回滚路径。BUSL-1.1、SSPL、Elastic License 2.0、Commons Clause 与 FSL 等按源码可用处理，默认禁止进入可再分发核心 [来源](https://spdx.org/licenses/BUSL-1.1.html)[来源](https://www.mongodb.com/legal/licensing/server-side-public-license)[来源](https://www.elastic.co/licensing/elastic-license)。DCO 签署但无 CLA 意味着不能单方重新许可贡献；若未来引入 CLA，需要法务批准并取得贡献者同意，商业模块保持 clean-room 隔离。

**CI 与目录门禁。** 许可扫描按文件级 allow 与 deny 策略在 CI 阻断，SBOM 保留 SPDX 与 CycloneDX 两种格式和 NOTICE；禁止把 LiteLLM enterprise/、Langfuse ee/ 与 web/src/ee、Arize Phoenix ELv2、Dify 附加条款、n8n SUL、Flowise 企业目录、Browserless SSPL、CloudCLI AGPL、Crush FSL 等目录或无许可来源的代码打包进发行物。依赖升级扫描 LICENSE、NOTICE、依赖树、模型卡、数据集卡与容器层；例外须有 owner、理由、隔离方式、到期日与复审。许可识别不是法律结论，发布前由开源办公室与外部律师评审。
