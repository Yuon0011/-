# 多策略规划服务接口

本阶段在现有 `POST /api/plan` 和 `POST /api/v1/ai/plan` 之外，增加：

```text
POST /api/v1/plans/compare
```

服务仍使用 Python 标准库 HTTP 服务，不增加第三方依赖。金额统一为整数分，时间统一为分钟。

## 请求

请求体复用 `/api/plan` 的完整 JSON：`members`、`places`、`route`、`travel`、`constraints` 和 `algorithm` 字段保持不变。额外增加 `comparison`：

```json
{
  "comparison": {
    "strategies": ["balanced", "mean", "min"],
    "seed": 7,
    "strategy_time_limit": 0.2,
    "total_time_limit": 0.8,
    "max_iterations": 3
  }
}
```

字段说明：

- `strategies` 可选，默认是 `balanced`、`mean`、`min`；重复项会去重。
- `balanced` 调用冻结的原始 A 组 ALNS 综合评分。
- `mean` 调用独立 Mean 目标适配器。
- `min` 调用独立 Min 目标适配器。
- `seed`、`strategy_time_limit`、`total_time_limit` 和 `max_iterations` 采用固定种子与明确时间上限；总时间预算耗尽后尚未启动的策略会标记为 `SEARCH_TIMEOUT`。

`algorithm.seed`、`algorithm.time_limit` 和 `algorithm.max_iterations` 仍可作为 comparison 未提供时的默认值。三种策略均执行同一套输入解析、3.1 必要条件预检、原始初始化、完整路线评价和独立可行性复核。

## 响应

顶层字段：

- `status`：`SUCCESS`、`PARTIAL_SUCCESS`、`PROVEN_INFEASIBLE`、`SEARCH_TIMEOUT`、`INVALID_INPUT` 或 `INTERNAL_ERROR`。
- `plans`：成功方案数组。完全相同的路线和时间安排只保留一条，并在 `strategies` 中列出对应策略。
- `strategyRuns`：每个请求策略的实际状态、耗时、失败原因和去重后的 `resultIndex`。
- `diagnostics`：预检、时间预算、种子和迭代设置。

每条 `plans` 至少包含：

`strategy`、`strategyLabel`、`strategies`、`route.order`、`route.visits`、`costs.breakdown`、`costs.total`、`meanSatisfaction`、`minimumSatisfaction`、`memberSatisfaction`、`interestCoverage`、`attractionCount`、`restaurantCount`、`travelMinutes`、`waitingMinutes`、`visitMinutes`、`budgetRemaining`、`constraints`、`solverStatus`、`elapsedMs` 和 `recommendationReasons`。

`interestCoverage` 只用于解释，不参与当前生产评分。`comparisonToBalanced`（当 balanced 成功且方案不是 balanced 时提供）记录平均满意度、最低满意度、总费用、交通时间的绝对变化，以及新增/移除地点；不计算基准为零的相对百分比。

### 失败示例

预算下界已经证明无解时：

```json
{
  "status": "PROVEN_INFEASIBLE",
  "plans": [],
  "strategyRuns": [],
  "diagnostics": {
    "feasibility": {
      "status": "PROVEN_INFEASIBLE",
      "reason_code": "BUDGET_LOWER_BOUND_EXCEEDED",
      "lower_bound": 34000,
      "available": 20000,
      "deficit": 14000,
      "search_skipped": true
    }
  }
}
```

预检通过但某个策略耗尽时间时，该策略只在 `strategyRuns` 中标记 `SEARCH_TIMEOUT`；其他成功方案仍会返回，整体状态为 `PARTIAL_SUCCESS`。超时不等同于数学无解，也不会填充静态路线。

## 本地运行

在仓库根目录运行：

```powershell
python -m shixing_algorithms.mvp_server --host 127.0.0.1 --port 8000
```

然后将 [`examples/plan_compare_request.json`](../examples/plan_compare_request.json) POST 到 `http://127.0.0.1:8000/api/v1/plans/compare`。对应的示例响应保存在 [`examples/plan_compare_response.json`](../examples/plan_compare_response.json)。

## 调整与预览

前端默认请求三策略比较。初步费用超过预算时，保留 BUDGET_LOWER_BOUND_EXCEEDED 和原始缺口。初步费用可支付但加上交通下界后超支时，返回 TRANSPORT_BUDGET_LOWER_BOUND。均衡策略穷尽全部候选顺序并明确报告无解时，整体无成功方案则返回 PROVEN_INFEASIBLE 和 EXHAUSTED_ORDERS。

POST `/api/v1/plans/preview` 接受同一完整规划请求并增加非空、无重复的 `order` 字符串数组。传入 `closedPlaceId` 时仅改变该位置。可替代点须同类，按最低成员得分、平均分、较低费用依次择优，若没有则复核跳过该站的路线。必去站关闭需先修改团队约束。预览没有持久化副作用。后续请求需将已确认关闭的 ID 加入 constraints.excluded。

成功时 HTTP 200 返回单方案 success、route、costs、satisfaction、constraints 等。临时关闭预览还包含 change.closedPlaceId 和 change.replacementId，后者为 null 表示跳过。格式错误或必去冲突返回 HTTP 400 和 INVALID_REQUEST，指定顺序不满足约束时返回 HTTP 400 和 ORDER_INFEASIBLE。见[可执行示例](report-v02.md)。

## 前端对接建议

前端只需把原 `/api/plan` 请求体增加 `comparison` 后调用新路径。优先展示 `plans`，并在每条卡片显示 `strategyLabel`、路线时间表、费用分项、满意度和 `recommendationReasons`。必须同时处理 `strategyRuns` 中的失败策略；当整体为 `PARTIAL_SUCCESS` 时，不应隐藏成功方案或将失败策略显示成可行路线。

原有 `/api/plan` 和 `/api/v1/ai/plan` 的成功响应及默认行为未改变。
