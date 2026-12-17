# 本项目 · 单日多人规划联调

## 本地启动

在包含 platform 和 shixing_algorithms 的整合分支根目录，使用 Python 3.10+ 执行

```powershell
python -m shixing_algorithms.mvp_server --port 8000
```

打开 [团队页](http://127.0.0.1:8000/platform/team.html)。原 [MVP](http://127.0.0.1:8000/) 和 [健康检查](http://127.0.0.1:8000/health) 仍可用。Ctrl+C 退出。直接打开 HTML 或只启动静态服务器无法调用算法。

1. 用新的浏览器会话体验默认四人成都周六示例。点击生成方案，查看酒店往返、时间表、费用、满意度及推荐理由。
2. 返回团队页，给第一位成员增加“历史”，预算改为 1000 元，点击其他区域保存。再次生成，检查团队预算为 3900 元，观察候选和顺序。
3. 在结果页点击修改投票，给宽窄巷子选“必须安排”，再生成。检查路线含宽窄巷子。将已必去的武侯祠设为排除可验证冲突提示，再点同一票取消。
4. 成员偏好和票保存在本机 localStorage。结果仅在当前标签页 sessionStorage 中保留最近一次成功快照。改条件后需重新生成。没有快照时直接打开 plan.html?source=algorithm 会提示返回团队页。

## 架构和变更

基于 MVP 3ca75c1（包含 f64a61c 和 d778465）。Git fetch 遇到连接重置，使用 GitHub API 读取 platform 的 b82425ed0424d9e8b469d49542f16d44fd81fc8b 快照并核验 75 个文件的 Git blob 哈希。导入提交 2b13eea 不含队友分支的祖先关系，后续团队合并前需对照最新 platform 差异，避免重复导入。

- shixing_algorithms/mvp_server.py 在 /platform/ 下按目录和后缀提供页面及资源，保留 POST /api/plan → service.plan_trip_json → planner.plan_trip → A 组 ALNS。异常返回结构化 500，未改搜索代码。
- platform/team.html、vote.html、plan.html 和 assets/js/pages/ 下三个同名脚本接入表单与计算视图。原示例行程仍用于普通 plan.html，算法路径跳过示例时间轴与地图。assets/css/product.css 提供布局。
- platform/assets/js/services/planning.js 集中构造请求、发起 fetch、转换及渲染响应。默认同源 /api/plan，无需 CORS。可在加载脚本前设置 window.PLAN_API_URL，分开部署建议通过同源反向代理，跨域直连需要目标服务允许对应来源。
- tests/test_mvp_server.py 增加静态资源、异常和无解测试。tests/platform_browser.cjs 为可选浏览器回归。运行产品无需安装浏览器测试库。

## 字段与业务假设

成员和地点共用美食、历史、自然、摄影、娱乐、建筑六维，选中为 1，其余为 0。核心按成员权重和归一化。无兴趣提示补选。沿用前端成员必去名称，提交前要求唯一匹配并转 ID。成员必去与本机必须安排票取并集，排除票进入 excluded。预设票数、喜欢、保留、节奏、交通偏好及避忌不参与评分。目标 min 或 mean 从 ALNS 档案选代表，不能保证全局最优。

单日团队上限暂取个人预算逐人转分再求和，不保证每人的实际花费。spot → attraction，统一票价按成员展开。food → restaurant，建设巷作为示例用餐点，全员每人 3500 分。时间为午夜起分钟，全天 0–1440，跨夜截到午夜，示例周六不处理节假日。以 hotel 和按 ID 排序的候选生成模拟矩阵，非自环相隔 k 个位置取 10+2k 分钟、400+100k 分。模拟值不代表真实距离。地点与价格为示例，顺序、分数和开销来自后端响应。

## JSON 联调

下面为浏览器实测请求和结果的字段节选，省略其余成员、地点、边和指标。完整可直接 POST 的小样本见 [MVP 请求](../examples/mvp_demo_request.json)。要查看当前团队的完整 JSON，在团队页开发者工具执行 `JSON.stringify(SX.planning.buildRequest(510,1350,'min'))`，或在网络面板查看 plan 的请求和响应。

```json
{
  "members":[{"id":"m1","weights":{"美食":1,"历史":1,"自然":0,"摄影":1,"娱乐":0,"建筑":0}}],
  "places":[{"id":"wuhou","kind":"attraction","features":{"美食":0,"历史":1,"自然":0,"摄影":1,"娱乐":0,"建筑":1},"ticket_prices":[5000,5000,5000,5000],"duration":120,"opens":480,"closes":1080}],
  "route":{"start_id":"hotel","end_id":"hotel","start_time":510,"end_by":1350},
  "constraints":{"budget":390000,"required":["renmin","wuhou","dongjiao","jiuyan"],"excluded":[],"min_attractions":1,"min_restaurants":1},
  "algorithm":{"method":"alns","objective":"min","seed":7}
}
```

```json
{"success":true,"route":{"order":["museum","renmin","wuhou","dongjiao","jiuyan","jianshe"]},"costs":{"total":39400},"constraints":{"satisfied":true}}
```

完整请求还需 travel.times 和 travel.costs 两个嵌套对象，覆盖全部有向边。响应按 route.visits 展示 arrival、waiting、start、departure，按成员 ID 展示 satisfaction.members。仅在 success 且 constraints.satisfied 时展示。400/500 读取 error.message，200 未找到路线读取 diagnostics.failure_reason，断网或 12 秒超时保留表单。

## 验证和边界

- 原研发目录 121 项通过。整合分支执行 `python -m unittest discover -s tests -q`，63 项通过。两套有重叠，不相加。
- 使用独立安装的 playwright-core 与本机 Edge，启动服务后运行 `node tests/platform_browser.cjs http://127.0.0.1:8000`（需 Node 能解析该包）。三次请求均真实转发给本地服务，逐项比对顺序、费用、最低满意度和推荐理由。默认路线 394 元，修改偏好后首站从宽窄巷子变为四川博物院，总计仍为 394 元。再要求宽窄巷子后总计 388 元。复现受历史偏好与运行时限影响。另验证非法时段、空对象 400 和浏览器中断请求提示。
- 未实现跨设备协作、真实地图、多日拆分、动态调整或 AI 讲解。B 可提供稳定地点 ID、逐人票价、餐厅人数与单价、按日期营业窗口和完整交通矩阵，替换 candidate 与 matrix 数据来源。D 可在用户确认后消费地点 ID、时间表、推荐理由与来源，返回独立讲解文本，不改写约束与费用。
