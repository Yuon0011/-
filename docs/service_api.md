# JSON 服务接口

`shixing_algorithms.service` 是产品前后端与核心算法之间的无依赖适配层。它不改变 `planner.plan_trip()` 的 Python API，也不引入 HTTP 框架；Web 服务可以直接把 HTTP JSON body 传给 `plan_trip_json()`，或把文本传给 `plan_trip_json_text()`。

## 请求格式

```json
{
  "members": [
    {"id": "alice", "weights": {"culture": 0.9, "nature": 0.6}}
  ],
  "places": [
    {
      "id": "museum",
      "kind": "attraction",
      "features": {"culture": 0.95, "nature": 0.2},
      "ticket_prices": [1000],
      "duration": 60,
      "opens": 540,
      "closes": 1080
    },
    {
      "id": "lunch",
      "kind": "restaurant",
      "features": {"culture": 0.1, "nature": 0.3},
      "meal_price": 800,
      "diners": 1,
      "duration": 45,
      "opens": 660,
      "closes": 900
    }
  ],
  "route": {
    "start_id": "hotel",
    "end_id": "hotel",
    "start_time": 540,
    "end_by": 1200
  },
  "travel": {
    "times": {"hotel": {"museum": 20, "lunch": 30}},
    "costs": {"hotel": {"museum": 100, "lunch": 150}}
  },
  "constraints": {
    "budget": 3000,
    "min_attractions": 1,
    "min_restaurants": 1,
    "required": [],
    "excluded": []
  },
  "algorithm": {
    "method": "alns",
    "objective": "min",
    "seed": 7,
    "max_iterations": 200,
    "time_limit": 5.0,
    "tie_tolerance": 1e-12,
    "max_exhaustive_places": 8
  }
}
```

### 字段约定

- 金额为整数最小货币单位，例如分；`ticket_prices` 按成员顺序填写。
- `features` 的维度必须与所有成员的 `weights` 完全一致，数值范围为 `[0, 1]`。
- `places` 同时承载选点数据和路线数据；`kind` 只能是 `attraction` 或 `restaurant`。
- 餐厅费用为 `meal_price × diners`，`diners` 不得超过成员数。
- 交通矩阵使用 JSON 可表达的嵌套对象；程序会转换为核心模块使用的 `(source, target)` 键。
- `method` 可选 `exhaustive`、`greedy`、`2opt`、`alns`；V1.0 默认使用原始 A 组 ALNS。
- `objective=mean` 最大化平均满意度，`objective=min` 最大化最低成员满意度。

## 响应格式

成功响应的主要结构如下：

```json
{
  "success": true,
  "method": "alns",
  "objective": "min",
  "recommendations": {
    "attractions": ["museum"],
    "restaurants": ["lunch"],
    "alternatives": []
  },
  "route": {
    "order": ["museum", "lunch"],
    "visits": [
      {"place_id": "museum", "arrival": 560, "waiting": 0, "start": 560, "departure": 620}
    ],
    "travel_time": 70,
    "waiting_time": 0,
    "stay_time": 105,
    "end_arrival": 745
  },
  "satisfaction": {
    "members": [{"member_id": "alice", "satisfaction": 0.72}],
    "average": 0.72,
    "minimum": 0.72
  },
  "costs": {
    "attraction": 1000,
    "dining": 800,
    "transport": 300,
    "total": 2100,
    "currency_unit": "minor"
  },
  "constraints": {
    "satisfied": true,
    "required": {"ids": [], "satisfied": true},
    "excluded": {"ids": [], "satisfied": true},
    "minimum_counts": {"attractions": 1, "restaurants": 1, "satisfied": true},
    "budget": {"limit": 3000, "used": 2100, "remaining": 900, "satisfied": true},
    "time_window": {"start_time": 540, "end_by": 1200, "route_end_arrival": 745, "satisfied": true}
  },
  "recommendation_reasons": ["..."],
  "diagnostics": {"iterations": 30, "archive_size": 2, "failure_reason": null}
}
```

每个 `route.visits` 项的 `waiting` 等于 `start - arrival`。`costs.total` 始终是景点、餐饮和最终访问顺序产生的实际交通费用之和，不重复加入早期固定交通估算。

格式错误返回：

```json
{"success": false, "error": {"code": "INVALID_REQUEST", "message": "..."}}
```

合法请求但没有可行方案时，仍返回完整响应，`success=false`，并在 `diagnostics.failure_reason` 中说明原因；这与请求格式错误不同。非法 JSON 文本返回 `INVALID_JSON`。

## 调用示例

```python
from shixing_algorithms.service import plan_trip_json

response = plan_trip_json(request_dict)
if not response["success"]:
    raise RuntimeError(response.get("error") or response["diagnostics"])
```

完整可运行示例见 `examples/service_json_example.py`。本适配层不包含 HTTP 服务器、认证、限流或持久化；这些属于产品集成层职责。
