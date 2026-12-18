---
title: AIHub 详细：开源、合规与附录 · 表 35：法域×角色×义务×证据矩阵（口径：AIHub 合规工作底稿，2026-12-04；非法律意见，须持证律师确认）（续）
lead: 表 35：法域×角色×义务×证据矩阵（口径：AIHub 合规工作底稿，2026-12-04；非法律意见，须持证律师确认）（续）
description: 表 35：法域×角色×义务×证据矩阵（口径：AIHub 合规工作底稿，2026-12-04；非法律意见，须持证律师确认）（续）
asof: 2026-12-18
---

**所属总览。** [返回 AIHub 总览](../../index.html) · [本节目录](../index.html)

**表 35（续）**

| 法域与框架 | 角色或触发 | 核心义务 | 上市前证据与控制 | 状态与责任人 | 依据 |
| --- | --- | --- | --- | --- | --- |
| 模型权重与数据 | AIHub 托管、镜像、离线包、OEM 或微调 | 五层权利结论；AUP 与归属传递；月活与禁止用途；不把开放权重当 OSI 开源；数据集单独许可 | 模型卡、LICENSE、哈希、审批与下架记录、ML-BOM | 默认不镜像；模型治理委员会 | [Gemma](https://gemma.ai/resources/terms.md)[MNPL](https://mistral.ai/news/mistral-ai-non-production-license-mnpl/) |
| 开源许可证 | 代码、容器、文档与依赖 | Apache 核心；MPL 文件级；GPL 与 AGPL 逐案，进程隔离不免责；LGPL 例外义务；禁止许可目录阻断 | 文件级 CI、SBOM、NOTICE、例外登记、DCO/CLA 记录 | 发布门；开源办公室与法务 | [AGPL](https://opensource.org/license/agpl-v3)[BUSL](https://spdx.org/licenses/BUSL-1.1.html) |
| 美国出口与制裁 | 软件、加密、模型、远程服务、人员与客户；外资或美国业务并购 | EAR 分类与 deemed export；ECCN 与许可；OFAC、BIS、欧盟英国制裁与被拒方；最终用途与目的地；远程访问限制；评估 CFIUS 管辖与申报 | 出口合规计划、分类记录、人员矩阵、筛查日志、合同条款、培训、CFIUS 评估 | 2027 前上线；出口合规官与法务 | [BIS 规则](https://www.govinfo.gov/app/details/FR-2026-11-19/2026-23529)[CFIUS](https://www.cfius.gov/) |
| 美国 ITAR 与涉密 | 国防技术数据、授权环境、FCL | DDTC 注册适用性、TCP、US-person、许可与环境要求；无 FCL 排除 classified；多租户不处理国防技术数据 | 注册与许可文件、TCP、人员审查、客户授权环境、数据流图 | 条件触发；法务与安全 | [22 CFR](https://www.govinfo.gov/content/pkg/CFR-2025-title22-vol1/pdf/CFR-2025-title22-vol1-chapI-subchapM.pdf) |
| 欧盟与中国两用物项 | 出口、再出口、软件或技术转移 | 欧盟两用物项许可与清单、中国两用物项出口许可；最终用途与最终用户审查；远程支持与视同出口控制 | 分类与许可记录、客户与用途审查、合同限制、培训 | 进入市场前；出口合规官 | [EU 2021/821](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32021R0821)[EU 2024/2547](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R2547)[中国条例](https://www.gov.cn/gongbao/2024/issue_11686/202411/content_6985161.html) |
| 美国 FedRAMP | 联邦云服务边界 | 20x Class 与影响级别对齐；SOC 2 Type II 前提；readiness 不等于 authorization；Rev5 停止新申请；self-hosted 与 hybrid 规则待发布 | 规则映射、评估证据、3PAO 安排、授权书、持续监控 | 目标 Class 以官方为准；公共部门负责人 | [20x](https://demo.fedramp.gov/20x/)[Class](https://www.fedramp.gov/2026/providers/start/class/) |
| 美国国防 | DoD IL、ATO、CMMC、FAR 与 DFARS | IL 与 ATO 独立；CMMC L1/L2/L3；合同 flow-down；数据权利与审计；FOCI 与人员隔离 | 评估证据、SPRS、C3PAO、合同条款、主体隔离 | 项目触发；公共部门与法务 | [CMMC](https://www.govinfo.gov/content/pkg/FR-2024-10-15/html/2024-22905.htm)[DFARS](https://www.govinfo.gov/content/pkg/FR-2025-09-10/html/2025-17359.htm) |
