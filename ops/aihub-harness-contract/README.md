# aihub-harness-contract

用途：定义 AIHub **harness of harnesses** 的稳定接口契约（`aihub.harness.v1`）：AIHub 控制面按任务契约和 `HarnessDescriptor` 选择逻辑 harness；每个 harness 只实现任务执行接口，具体后端（DSH、OpenHands、LangGraph、其他 runtime）可替换，不把后端 SDK 类型泄漏给上层调度。

**边界**：本目录只实现契约数据类、adapter 协议、替换兼容性检查与合成测试；**不是 AIHub 多级调度器实现**，不包含运行时、队列、预算、租约、证据存储或具体 provider adapter。AIHub 第 4.8 节仍为“设计 N，未实现”。

## 接口

- `HarnessDescriptor`：`harness_id` 是稳定逻辑 ID；`backend` 标识实现后端（如 `dsh`/`openhands`）；`contract_version` 必须为 `aihub.harness.v1`；`task_kinds`、`capability_tags`、`input_schema`/`output_schema` 是调度可见字段；`implementation_digest` 仅用于审计。`scheduler_view` 明确不包含 digest/backend。
- `TaskEnvelope`：控制面传给单个 harness 的小任务信封：`task_id`、`task_kind`、`contract_version`、`input`、`idempotency_key`、可选 deadline/budget。
- `RunEvent`：归一化生命周期事件（`started/progress/approval_required/artifact/completed/failed/cancelled`），同一 run 内 `seq` 单调。
- `HarnessResult`：终态结果：`status`、`output`、`artifacts`、`error`。
- `Harness`（`typing.Protocol`）：`describe()`、`start(task)`、`events(run_id)`、`result(run_id)`、`cancel(run_id)`；具体实现可同步或异步包装，但对外必须归一化；`start` 对同一任务幂等。

## 替换约束

`assert_replacement_compatible(old, new)` 检查替换后上层调度假设不变：

1. `harness_id`、`contract_version` 不变；
2. `input_schema`、`output_schema` 不变；
3. 新实现覆盖旧实现的全部 `task_kinds` 与 `capability_tags`（可以新增，不可删减）；
4. `backend` 与 `implementation_digest` 可变，但不属于调度选择字段。

替换流程应：注册新实现 → 运行契约测试/兼容检查 → 以相同 `harness_id` 切换实现引用（或经过控制面的版本化 registry）→ 保留旧实现回滚点。AIHub 的调度器只读取 descriptor/task contract；不应 `import` DSH/OpenHands 等具体模块。

## 用法

仅用 Python 3.10+ 标准库，从仓库根执行：

```bash
python3 -B -m unittest discover -s ops/aihub-harness-contract/tests -p 'test_*.py' -v
```

## 背景

这一层把“选择哪个 harness”和“harness 内部怎么实现”分开：上层可以用 `compatible_harnesses()` 只按 descriptor 做任务类型匹配，实际执行通过 `Harness` 协议注入；DSH/OpenHands 等只需提供 adapter。先前验证的 DSH、OpenHands SDK 等是 adapter 候选，不是调度器的一部分。
