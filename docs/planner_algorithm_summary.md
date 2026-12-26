# 旅游规划产品算法摘要

本文档说明本发布分支中可供产品服务调用的最小算法闭环。正式项目名称尚未确定，文档使用“本项目”。

## 算法流程

1. `service.py` 将 JSON 请求解析为成员、候选地点、费用、交通矩阵、时间窗和硬约束。
2. `feasibility.py` 在搜索前检查必去/排斥冲突、数量、预算和时间的安全必要条件。预检通过只表示 `UNKNOWN`，不代表已经证明存在路线。
3. 默认 `balanced` 调用远程 main 中保留的原始 ALNS；`mean` 和 `min` 由 `objective_search.py` 提供实验性目标适配。原始搜索算子和评分核心未在本分支替换。
4. `plan_comparison.py` 可在同一输入上运行三种策略，使用完整评价器复核、去重并生成相对 balanced 的确定性解释。
5. `mvp_server.py` 提供 `/api/plan`、`/api/v1/plans/compare` 以及本地 AI 解析、偏好和讲解接口。

## 三种产品策略

- `balanced`：默认综合方案，保持主干服务的原始 ALNS 调用。
- `mean`：平均成员满意度优先。
- `min`：最低成员满意度优先，并由目标适配器处理平局。

策略结果不被声称为全局最优；ALNS 是受迭代次数和时间限制的启发式搜索。预检不能证明可行时，服务仍会返回搜索状态，而不会把超时伪装成数学无解。

## 输入和输出约定

- 地点 ID 在请求内唯一；地点类型为 `attraction` 或 `restaurant`。
- 金额统一为整数分（例如 `3500` 表示 35 元）。
- 时间和停留时长统一为整数分钟。
- 成员使用 `weights` 描述兴趣权重；`required` 和 `excluded` 分别表示必去与排斥地点。
- `/api/plan` 返回单方案的路线、到达/等待/离开时间、分项费用、满意度和约束检查。
- `/api/v1/plans/compare` 额外返回策略运行状态、去重后的方案、`interestCoverage` 和相对 balanced 的变化解释。

可行性状态包括 `UNKNOWN`（必要条件预检通过，等待搜索）、`PROVEN_INFEASIBLE`、`SEARCH_TIMEOUT` 和 `INVALID_INPUT`。成功方案的 `constraints.satisfied` 必须为真。

## 本地运行

项目只依赖 Python 标准库。建议从本目录启动：

```powershell
python -m shixing_algorithms.mvp_server --host 127.0.0.1 --port 8000
```

健康检查：`GET http://127.0.0.1:8000/health`。接口示例见 `examples/plan_compare_request.json` 和 `examples/chengdu_full_request.json`。

## 已知限制

- 交通矩阵、餐饮价格和票价由请求方提供；本发布分支不接入未经授权的外部数据。
- 本版本面向单日规划，不包含动态重规划、多日行程、地图导航、认证、数据库或限流。
- 本地 AI 端点使用知识库和确定性规则；没有配置外部模型时仍可运行，但不应将本地讲解视为实时事实核验。
- `fairness.py`、大规模实验脚本和历史审计数据属于研发/实验资产，本次没有作为产品运行依赖迁移。
