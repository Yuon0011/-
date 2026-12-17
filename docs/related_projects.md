# 相关项目调研

调研日期：2026-12-10。

本项目只吸收公开项目的架构思想和接口组织方式，不复制第三方代码。除明确标注外，不把这些项目作为本项目运行依赖。

|项目|链接|可借鉴内容|许可证核验|本项目处理|
|---|---|---|---|---|
|GroupRecs|https://github.com/PriyamKeshri/GroupRecs|群体推荐的 average、least_misery、most_pleasure、fairness_aware 等聚合策略；把群体目标作为可替换策略接口|指定仓库页面在本次调研中无法稳定访问，许可证未核实|只记录策略思想，不复制代码，不作为依赖|
|ALNS|https://github.com/N-Wouda/ALNS|将 destroy、repair、acceptance、operator selection 和停止条件分离；算子注册和权重更新接口清晰|仓库页面标注 MIT License|本项目保留自己的 A/B/C/D 实现，只借鉴模块边界|
|trip-planner|https://github.com/dguywhoknows/trip-planner|AI 行程生成与本地确定性路线逻辑分离；营业时间、等待、费用展示；最近邻和 2-opt 路线改进|仓库页面标注 MIT License|本项目使用已有 Python 路线模块，不复制 JavaScript 实现|
|AI-Travel-Planner|https://github.com/lxay-gupta/AI-Travel-Planner|将 AI 数据收集/行程生成与确定性组合预算优化拆开|指定仓库页面未显示可确认的 LICENSE；不得复制其代码|本项目只借鉴分层思想，不接入其代码或依赖|
|optw_rl|https://github.com/mustelideos/optw_rl|带时间窗的定向越野问题、beam search/active search 和后续强化学习路线优化思路|仓库页面标注 MIT License|仅作为后续研究参考，V1.0 不引入深度学习|
|OR-Tools|https://github.com/google/or-tools|时间窗、车辆路线和硬约束的建模方式；可作为未来工程化求解器参考|仓库页面标注 Apache-2.0 License|V1.0 不引入依赖，继续使用标准库与现有基线|

## 已吸收的 V1.0 设计

1. 群体满意度和公平性指标保持分开：入口支持 mean/min 目标，输出同时保留平均满意度和最低成员满意度；不把二者隐藏为单一“智能分数”。
2. 数据/评价/搜索分层：成员偏好先生成效用矩阵，联合选点和路线评价使用统一硬约束，搜索方法只负责产生候选方案。
3. 路线结果必须展示营业时间等待、实际交通费用和总费用，避免把固定交通估算重复计费。
4. ALNS 算子和停止条件保留在既有模块；V1.0 默认使用原始 A 组，B/C/D 仅作为实验模块。
5. AI 数据收集和确定性优化保持可替换边界；V1.0 不接入外部 API、LLM 或未经确认的数据源。

