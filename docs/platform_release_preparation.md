# A+C 整合 release 分支本地准备报告

## 结论

本地历史保留型重建已完成。`integration/platform-mvp-base` 保留 `feature/mvp-demo` 与队友 `platform` 的完整可追溯历史。`integration/platform-planner-release` 只在这个基础上 cherry-pick 原联调提交 `21f2c7d`，未迁移重复快照提交 `2b13eea`。本轮没有推送、没有创建 PR，也没有修改远端分支。

## 分支结构和操作记录

|分支|头提交|说明|
|---|---|---|
|`integration/platform-planner`|`21f2c7d`|原有整合分支，保留不动|
|`integration/platform-mvp-base`|`a3d75bd`|从 `3ca75c1` 正常 merge `b82425e`，使用 `--no-ff`|
|`integration/platform-planner-release`|`56a4012` + 本地报告提交|功能联调提交为 `56a4012`；其后仅有本地审查文档提交|

merge-tree 预演返回无冲突树 `c3a175fad1860c4239bbbc00a4ffbd5b23ed17c9`。实际 merge 无冲突。cherry-pick 无冲突，生成新提交 `56a4012`，没有改写原提交。

基础分支同时满足以下两个祖先关系。

- `b82425e` 是基础分支祖先，队友 platform 的 33 个提交可追溯。
- `3ca75c1` 是基础分支祖先，MVP、JSON 服务和核心算法历史可追溯。

## 文件完整性和差异

原始 platform 固定提交包含 75 个文件。release 分支逐路径检查，75 个文件全部存在，没有缺失。基础分支的 `platform/` 子树与原始 `b82425e` 的子树完全相同。

`56a4012`（release 分支的联调提交）相对基础分支只包含联调提交的 12 个文件。
其后仅增加本地审查文档提交；因此完整分支差异是“12 个联调文件 + 本地审查报告”，不把
报告计入功能变更。报告提交的 SHA 会随本报告修订而变化，不能作为联调补丁标识。

|路径|变化|
|---|---|
|`docs/platform_algorithm_integration.md`|新增联调说明|
|`platform/assets/css/product.css`|增加规划结果样式|
|`platform/assets/js/pages/plan.js`|增加算法结果视图|
|`platform/assets/js/pages/team.js`|接入成员预算展示和规划入口|
|`platform/assets/js/pages/vote.js`|保留投票交互并移除预设方案展示|
|`platform/assets/js/services/planning.js`|新增前端请求与响应适配层|
|`platform/plan.html`|加载规划适配器|
|`platform/team.html`|加入单日规划表单|
|`platform/vote.html`|加入规划入口|
|`shixing_algorithms/mvp_server.py`|增加 platform 静态资源和异常响应处理|
|`tests/platform_browser.cjs`|新增 Edge 端到端测试|
|`tests/test_mvp_server.py`|新增整合静态资源、异常和无解测试|

相对 `feature/mvp-demo`，核心算法文件 `alns.py`、`evaluator.py`、`exhaustive.py`、`joint_selection.py`、`planner.py`、`preferences.py`、`route_optimization.py` 和 `service.py` 的 blob 均一致。唯一被修改的 Python 核心外围文件是 `mvp_server.py`，搜索策略与评价口径未改动。

## 测试结果

|检查|结果|
|---|---|
|研发目录 `python -m unittest discover -s tests -q`|121 项通过，45.490 秒（本轮复核）|
|release 分支同一命令|63 项通过，0.747 秒（本轮复核）|
|Python 编译检查|`shixing_algorithms` 目录 Python 文件全部通过|
|HTTP 接口|`/health` 返回 200，根页面和 platform 的 team、vote、plan 返回 200|
|原 MVP 页面|通过，原有根页面仍可访问|
|三组 ALNS 场景|默认、必去 museum、预算不足分别返回成功、成功和结构化无解结果。示例总费用为 3700 分，预算不足场景没有伪造方案|
|Edge 浏览器端到端|通过。三次真实 POST `/api/plan` 返回 39400、39400、38800 分，路线顺序、费用、最低满意度和推荐理由逐项核对|

浏览器测试运行后临时服务已关闭。没有执行正式实验，也没有生成新实例。

本轮最终复核中，Python 单元测试、编译检查和独立 HTTP smoke test 均再次通过。仓库没有
固定 `playwright-core` 依赖，直接从 release 工作树运行浏览器脚本时首先会遇到模块缺失；
临时使用外部检查目录提供模块后，当前沙箱中的 Edge 进程在页面加载前退出。因此本报告中
的 Edge 通过记录来自此前同一 release 代码的成功联调运行，当前复核未把浏览器环境错误误报
为应用错误；团队在 CI 或已配置 Playwright/Edge 的环境中应重新执行该脚本。

## 安全检查

已检查 API 密钥、私钥头、凭据 URL、个人绝对路径和常见敏感文件名。没有发现真实服务密钥。platform 原有登录页包含固定演示账号口令，这是演示代码，不能用于实际认证，正式部署前应移除或替换。该值没有复制进本报告。

## 远端操作状态

本轮没有 `git push`、没有创建远程分支、没有创建 PR、没有合并 PR。原 `main`、`platform`、`feature/mvp-demo` 和 `integration/platform-planner` 均未修改。工作树中原先未跟踪的 `docs/github_integration_release.md` 仍保留，没有删除。

## 推荐 PR

建议的源分支是 `integration/platform-planner-release`（功能联调提交 `56a4012`，其后仅有本地
报告提交）。建议目标是与
`integration/platform-mvp-base` 对应的共享基础分支。该目标目前只存在本地，团队共享基础
分支后再创建 PR，可以让 PR 只显示 12 个联调文件；本地准备报告可单独保留或按团队审查
要求处理。若团队决定先把双方基础历史合入 `main`，则以包含双方历史的 `main` 作为目标，
并重新检查差异。

## 最后一次只读核验

- 核验开始时真实 release HEAD 为 `e1efc648bd5defd79daae07c98940c3aa328333d`；其父提交 `56a4012` 才是实际联调提交。随后本报告再次修订，只会新增文档提交；功能补丁标识仍固定为 `56a4012`。
- `21f2c7d` 与 `56a4012` 的 stable patch-id 均为 `f5497c7cf3ea8cb732821a1fff5b9b8b0f92c958`，cherry-pick 补丁内容一致。
- `b82425e` 和 `3ca75c1` 均是 `integration/platform-mvp-base@a3d75bd` 的祖先。实际存在的分支名是 `integration/platform-mvp-base`；没有另建 `integration/platform-planner-base`。
- `integration/platform-mvp-base` 的两个父提交正是 `3ca75c1` 与 `b82425e`；release 的功能父提交正是 `56a4012`。
- `56a4012` 相对基础分支的功能差异恰为 12 个文件；分支其后的第 13 个差异仅是本报告。
- `alns.py`、`evaluator.py`、`exhaustive.py`、`joint_selection.py`、`planner.py`、`preferences.py`、`route_optimization.py`、`service.py` 的基础分支与 release Git blob 全部一致。
- 工作区没有已跟踪文件修改或删除；原先未跟踪的 `docs/github_integration_release.md` 仍存在且未被纳入提交。
- Edge 测试状态保持如实记录：此前同一代码版本通过；本轮环境未能复跑，不能视为本轮复测通过。

建议 PR 标题为“接通团队偏好、投票与单日 ALNS 规划”。描述应说明成员偏好、投票约束、`POST /api/plan`、真实 ALNS 结果展示和原 MVP 保留。交通、餐费和矩阵目前仍是明确标记的示例数据。

## 尚存风险

- platform 原始提交历史只在本地对象库中完成重建，release 分支尚未推送，远端 PR 尚不存在。
- 前端当前是单日规划，跨设备协作、多日拆分、动态调整和 AI 讲解没有接入。
- 真实 B 组数据需要补充地点 ID、票价、餐厅人均消费、营业窗口和完整交通矩阵。
- 固定演示认证仍需在产品发布前处理。
