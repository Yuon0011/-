# 3.6.1 算法产品化与多策略规划服务报告

## 范围

本阶段从 `916402c` 建立 `feature/planner-product-v1`，只做后端产品化适配，不开展新的算法研究，不修改原始 ALNS、满意度模型、历史实验结果或前端页面。

## 实现内容

- 新增 `shixing_algorithms/plan_comparison.py`：统一解析请求、执行必要条件预检、串行运行 `balanced`/`mean`/`min`、逐策略隔离失败、完整路线复核、指标标准化、去重和确定性中文解释。
- `balanced` 直接调用原始 `alns.search`，并保持原始平均效用与 Pareto 选择路径。
- `mean` 和 `min` 调用已验证的 `objective_search.search_with_objective`，不改变其目标比较规则。
- `shixing_algorithms/mvp_server.py` 新增 `POST /api/v1/plans/compare`，原有 `/api/plan` 和 `/api/v1/ai/plan` 路径保持不变。
- `shixing_algorithms/__init__.py` 导出 `compare_plans_json`。
- 新增多策略接口文档、请求/响应示例和 `tests/test_plan_comparison.py`；扩充 HTTP 服务测试。

## 服务行为

公共预检证明无解时返回 `PROVEN_INFEASIBLE` 并且 `strategyRuns` 为空，不启动 ALNS。预检通过后，每个策略有独立的单策略时间限制，同时受总请求时间限制；一个策略超时不会阻止其他策略展示，整体标记为 `PARTIAL_SUCCESS`。所有成功方案都通过现有完整评价器的预算、数量、必去、排斥、营业时间和交通矩阵复核。

完全相同的访问顺序和访问时间只保留一条方案，并将对应策略放在 `strategies` 字段中；访问顺序或时间不同的方案不会合并。`interestCoverage` 只用于解释，未进入生产评分。

## 固定演示请求的真实结果

使用 `examples/plan_compare_request.json`，固定 seed=7、三种策略、单策略 0.2 秒、总预算 0.8 秒和 3 轮搜索，实际响应为：

| 项目 | 结果 |
|---|---|
| 整体状态 | `SUCCESS` |
| 三策略运行 | balanced/mean/min 均 `SUCCESS` |
| 去重后方案数 | 1 |
| 合并策略 | balanced、mean、min |
| 路线 | `museum → food` |
| 平均满意度 | 0.4109649123 |
| 最低满意度 | 0.4052631579 |
| 总费用 | 3700 分 |
| 交通/等待/游览 | 48 / 0 / 60 分钟 |
| 预算剩余 | 300 分 |

三种策略在该小型演示输入上产生完全相同的路线，因此服务只展示一条合并方案；这不是静态路线填充，而是三次真实搜索结果经路线键去重后的结果。完整 JSON 保存在 `examples/plan_compare_response.json`。

## 测试

执行：

```powershell
python -m unittest discover -s tests -q
```

结果：**138 项通过，1 项既有跳过**。

新增测试覆盖：

1. 三策略真实调用及标准指标。
2. 策略选择和随机种子传递。
3. 相同路线去重及策略列表。
4. 预检证明预算无解时不启动策略。
5. 非法输入状态。
6. 单策略失败时的部分成功。
7. 解释中的指标差值与实际响应一致。
8. HTTP `POST /api/v1/plans/compare`。

## 启动与调用

```powershell
python -m shixing_algorithms.mvp_server --host 127.0.0.1 --port 8000
```

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/plans/compare `
  -H "Content-Type: application/json" `
  --data-binary "@examples/plan_compare_request.json"
```

## 当前限制

- 三策略按顺序运行，受总请求时间预算保护；当前没有并发执行。
- `balanced`、`mean`、`min` 仍使用各自已有搜索实现，服务层没有新增全局最优保证。
- 演示数据中的交通时间、交通费用和餐饮价格仍是人工构造数据。
- 本阶段未修改前端，前端需要按 `plans` 和 `strategyRuns` 字段接入多方案卡片。
- Leximin、Nash、Regret-2、饱和效用和覆盖效用仍属于实验模块，不进入产品策略列表。

## 保护核验

本阶段未修改原始 ALNS、`preferences.py`、`evaluator.py`、`joint_selection.py`、`route_optimization.py` 或历史实验数据；未启动大规模实验，未推送远程仓库，未创建 PR。
