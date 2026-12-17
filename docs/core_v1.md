# 旅游AI项目核心算法 V1.0

## 目标

V1.0 把已有模块串成一个可独立运行的确定性规划入口：

~~~text
成员偏好
  -> preferences.evaluate_preferences
  -> 成员—地点效用矩阵
  -> 地点集合与实际费用
  -> 路线顺序和时间窗
  -> evaluator.evaluate_plan
  -> 统一旅行方案
~~~

默认搜索使用原始 A 组 ALNS。B/C/D 和预算、检查点、诊断代码继续保留为实验模块，不进入默认入口。

## 输入

使用 TripRequest：

- members: Sequence[Member]
- candidates: Sequence[JointCandidate]
- places: Sequence[RoutePlace]
- travel_times、travel_costs
- start_id、end_id
- budget（整数分）
- start_time、end_by（整数分钟）
- min_attractions、min_restaurants
- required、excluded

景点的费用是逐成员票价之和；餐厅费用是人均消费乘实际用餐人数；交通费用只使用路线矩阵的实际边费用。所有候选路线最终由统一评价器重新核对，避免第三阶段固定交通费重复计入。

## 输出

TripPlan.as_dict() 返回：

- selected_attractions、selected_restaurants
- visits：地点到达、开始和离开时间
- 每位成员满意度、平均满意度、最低成员满意度
- 景点费、餐饮费、交通费、总费用
- 交通时间、等待时间、停留时间和终点到达时间
- recommendation_reasons
- 并列方案 alternatives
- 失败时的 failure_reason

推荐理由是对已计算指标和硬约束的解释，不是外部 AI 生成的事实陈述。

## 方法

- exhaustive：枚举可行地点集合及所有访问排列，适合小实例准确基线。默认最多 8 个候选地点，调用方可显式提高上限。
- greedy：对每个可行地点集合调用既有路线贪心构造，再由统一评价器确认。
- 2opt：从每个可行地点集合的贪心路线出发调用既有 2-opt，再由统一评价器确认。
- alns：调用冻结的 shixing_algorithms.alns.search，即原始 A 组；返回档案中按 mean 或 min 目标选择展示方案。

选择目标只决定代表方案排序：

- objective="mean"：优先平均成员满意度，再看最低成员满意度；
- objective="min"：优先最低成员满意度，再看平均成员满意度。

交通时间、等待时间和总费用保留为独立指标，不被隐藏成真实满意度。

## 使用

~~~powershell
python examples/core_v1_example.py
python -m unittest discover -s tests -v
~~~

或：

~~~python
from shixing_algorithms.planner import TripRequest, plan_trip

plan = plan_trip(request, method="alns", objective="min", seed=7)
print(plan.as_dict())
~~~

## 数学定义

成员 i 对地点 j 的效用为：

U_ij = Σ_k (w_ik / Σ_l w_il) x_jk

选定地点集合 S 后：

s_i(S) = (1 / |S|) Σ_(j∈S) U_ij

mean(S) = (1 / m) Σ_i s_i(S)

min(S) = min_i s_i(S)

路线的硬约束包括地点营业时间、终点截止时间、最少景点/餐厅、必去/排斥和总预算。总消费为：

景点门票费 + 餐饮费 + 实际路线交通费

V1.0 不把平均满意度和最低满意度相加，也不把费用、时间和满意度直接相加。

## 当前限制

- 交通矩阵是人工构造的静态数据；
- 选择和路线均适合小规模实例；
- 穷举复杂度随地点数量呈指数/阶乘增长；
- ALNS 的时间上限受机器速度影响；
- 不接入外部 API、LLM、深度学习或动态重规划；
- 结果不声称优于任意基线。
