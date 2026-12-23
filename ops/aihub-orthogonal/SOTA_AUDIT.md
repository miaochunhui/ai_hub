# 最新版本页面 SOTA 一致性审计

- 审计日期：2026-12-23
- 范围：仅 `ai-content/aihub.md`、`positioning/index.md`、`roadmap/index.md`、`architecture/benchmark/hard/index.md`、`competitive.md`、`technical/mesh-10m/index.md`、`technical/mesh-30m/index.md`、`architecture/benchmark-30min/index.md`、`architecture/benchmark/sixarm/index.md`（共 9 页）。
- 保留页未改：`standards/index.md`、`results/index.md`、`architecture/benchmark/index.md`、`data-sharing/index.md`、`evaluation/*`、`standards/full-tests/*`。
- 对齐口径：正式主档为 **30m 正交 model×harness**（bank-A 64 题=1 项目、整体交付耗时+完整性、k=5、cap 1800s；Harness 轴固定 `deepseek-flash`；Model 轴固定 `dsh` 待统一重跑）；五档为 `3m/10m/30m/100m/full`；3m/10m 为小档诊断；100m 6000s 为已接受超长例外；full=full-tests Top30 101,318 外部题库分桶；旧 30m 五题库逐题、旧 harness.html v035、model-compare v006 仅历史/参考。

## A4 校验（`/tmp/aihub-a4-tools/check_a4.py`）

| 源文件 | 输出 | PDF 页数 | body_bytes | 结果 |
| --- | --- | ---: | ---: | --- |
| `aihub.md` | `aihub/index.html` | 1 | 4509 | 通过 |
| `aihub/positioning/index.md` | `aihub/positioning/index.html` | 1 | 3856 | 通过 |
| `aihub/roadmap/index.md` | `aihub/roadmap/index.html` | 2 | 6725 | 通过（原 3 页，已压缩） |
| `aihub/architecture/benchmark/hard/index.md` | `aihub/architecture/benchmark/hard/index.html` | 2 | 6105 | 通过 |
| `aihub/competitive.md` | `aihub/competitive/index.html` | 2 | 12186 | 通过（原 3 页，已压缩） |
| `aihub/technical/mesh-10m/index.md` | `aihub/technical/mesh-10m/index.html` | 2 | 6172 | 通过 |
| `aihub/technical/mesh-30m/index.md` | `aihub/technical/mesh-30m/index.html` | 2 | 8500 | 通过 |
| `aihub/architecture/benchmark-30min/index.md` | `aihub/architecture/benchmark-30min/index.html` | 2 | 7984 | 通过 |
| `aihub/architecture/benchmark/sixarm/index.md` | `aihub/architecture/benchmark/sixarm/index.html` | 2 | 7183 | 通过 |

## 每页修改

### 1. `aihub.md`
- 保留五档 `3m/10m/30m/100m/full`、30m 正交主档口径。
- 在测评结果条明确 Harness 轴 7 臂运行中 **openworker 首轮 rc=1 为 proxy 基础设施失败，如实标注**，不将其写成能力失败，也不写入未完成的具体结果。

### 2. `aihub/positioning/index.md`
- `asof` 更新为 2026-12-23；将“五档基准”明确为“五档基准体系”。
- 复核无“四档/仅冒烟/k=3 SOTA/pi 为 SOTA”等旧口径；历史 A/B、六臂与 harness.html 交叉验证继续明确标为历史/参考协议。

### 3. `aihub/roadmap/index.md`
- 删除旧口径：“4 档基准”“3m 仅冒烟”“10m/30m × k=3”“P0 已完成”“当前基线（2026-12-19）”“10m/100m 完整端到端未完成”等表述。
- 明确五档、30m 正交主档（Harness 轴 k=5 运行、Model 轴待重跑）、3m/10m 小档诊断、100m 6000s 例外、full 外部 Top30；旧逐题、harness.html v035、model-compare v006 仅历史。
- P0 状态改为“进行中”；P1 MVP 标明为历史旧逐题 3m 8 题、非当前主档；P2/90 天优先项改为围绕 30m 正交主档与 100m 端到端、k=5。
- openworker 首轮 proxy 基础设施失败按要求如实标注。
- 大幅压缩风险/重复描述，从 3 A4 压到 2 A4。

### 4. `aihub/architecture/benchmark/hard/index.md`
- 修正“新四档”为五档并指向 Benchmark 入口。
- 将 L2 Hard 页标题、描述、小节标题与说明统一标为“旧 L2 Hard / 已并入 100m / 历史参考”，明确不与当前 30m 项目级正交主档混算。
- `asof` 更新为 2026-12-23；保留原 k=2 历史基线数据，不改变其历史事实。

### 5. `aihub/competitive.md`
- 口径从“10m/30m × k=3（2026-12-19）”改为当前五档与 30m 项目级正交主档（Harness 轴固定 deepseek-flash；Model 轴固定 dsh 待统一重跑）。
- Harness 表内所有 30m 数字明确标注为“旧 30m 逐题 k=3 历史参考”，避免被误读为当前主档排名；未引入未完成的 30m 正交结果。
- 压缩 Harness/Skill 表格与折叠明细文字，从 3 A4 压到 2 A4；保留 Top 10、折叠其余项、镜像/源码归档与边界信息。

### 6. `aihub/technical/mesh-10m/index.md`
- 删除“SOTA 方案 pi”“SOTA pi”“已发布七臂公平 10m SOTA”等当前 SOTA 口径；改为“旧协议参照 pi（历史记录）”。
- 明确本页为 2026-12-20 旧 10m 逐题（120s/题、k=3）历史协议，不参与当前 30m 正交主档，也不与当前项目级 10m 诊断（24 题=1 项目、k=5、cap 600s）混算。
- 补充当前五档与 3m/10m 诊断、100m/full 定位；保留原历史实测数字与结论。

### 7. `aihub/technical/mesh-30m/index.md`
- 删除“2026-12-22 300s 公平重测排名”“30m SOTA 基线”“30m 已发布 SOTA 基线为 claude-code”“SOTA child”等旧/过时口径；改为历史 120s 逐题协议与旧七臂参考。
- 明确当前五档、30m 项目级正交主档（bank-A 64 题=1 项目、k=5、cap 1800s；Harness 轴固定 deepseek-flash，Model 轴固定 dsh 待重跑）；本页旧 120s/k=3 结果仅为历史/参考，pi 独立复测不构成当前主档 SOTA。
- 保留质量门失败分析与撤回 1.77× 对比的历史结论；2 A4 内。

### 8. `aihub/architecture/benchmark-30min/index.md`
- 页眉 lead/description 加“历史参考”标识，`asof` 更新为 2026-12-23。
- 历史协议说明扩展为完整五档口径：30m 正交主档、3m/10m 小档诊断、100m 6000s 例外、full 外部 Top30 分桶；本页旧 30m 逐题/质量门基线仅历史。
- 数据目录中“SOTA 调研数据”标明为历史调研快照；保留原 2026-12-18 历史实测数据；2 A4 内。

### 9. `aihub/architecture/benchmark/sixarm/index.md`
- 页眉 lead/description 加“历史参考”标识，`asof` 更新为 2026-12-23。
- 历史协议说明扩展为完整五档口径，明确本页旧六臂逐题并行协议仅历史，不与当前 30m 项目级正交主档混算。
- 保留原六臂 384 episodes 历史实测、失败明细与边界；2 A4 内。

## 交叉检查结果

- 9 页中已无 `四档`、`4档`、`仅冒烟`、`pi 为 SOTA`、`k=3 SOTA`、`30m SOTA 基线` 等当前口径表述。
- 仍出现 `300s` 的仅 `mesh-30m`，且已明确标为“旧逐题 300s 协议重测均为历史/参考”；仍出现 `SOTA` 的仅旧 benchmark 页中“SOTA 调研快照/统计 SOTA 门/公开 SOTA 锚点/外部 SOTA benchmark”等方法论或历史链接表述，不构成当前排名口径。
- `k=3` 仅作为旧逐题历史协议标注保留；当前主档统一为 k=5。

## 仍存问题 / 不在本任务范围

1. **30m Harness 轴 5 个 repeat 尚未齐全**：截至本次审计，`/hf3fs-jd/data/tmp/aihub-harness-30m-20261223/30m/` 仅 r1 有部分结果，r2–r5 尚未产出，5 个 `summary.json` 未完成。本任务页面未写入任何未完成 30m 具体结果；待结果齐全后由对应结果页 worker 汇总，不能提前写不完整结果。
2. **openworker 首轮 rc=1**：明确为 `'Harness rejected the request...'` / proxy `model_not_found` 基础设施失败，不是能力失败；后续页面/结果必须如实标注为基础设施/proxy 失败，不得静默重试或伪造。本次仅在 `aihub.md`、`roadmap/index.md` 中加了如实标注提示，未新增/篡改 30m 数据。
3. **范围外页面仍含旧口径**：`ai-content/aihub/technical/index.md` 仍保留“历史 120s 标准 10m/30m 实测（...不参与 2026-12-22 300s 公平重测排名）”“SOTA pi 55.32s”“30m 已发布 SOTA 基线”等旧表述，不在本任务 9 页范围内，未修改；建议其归属 worker 按本审计口径修正。
4. **保留页未改**：按要求未修改 `standards/index.md`、`results/index.md`、`architecture/benchmark/index.md`、`evaluation/*`、`data-sharing/index.md`、`standards/full-tests/*`。其中 `architecture/benchmark/index.md` 仍写旧 30m 五题库“项目级重跑待做”等保留页口径，若与最新正交主档需要进一步统一，应由保留页负责人确认处理。
5. 历史页（hard、benchmark-30min、sixarm、mesh-10m、mesh-30m）保留原始历史数据与旧协议事实，已明确标为历史/参考；未重跑历史数据，这属于预期行为而非未修正口径。
