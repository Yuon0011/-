# 拾行 AI 计划书 V0.2 核对与验收记录

## 结论

以计划书 2.2 节、3.2 节、第四章和附录 A.1 至 A.9 为依据。初赛验收范围是成都四人单日游。当前可在一台设备完成导入、偏好确认、投票、比较、选线、调整和讲解。跨设备实时协作、真实供应商数据和实地验证仍待完成。

[GitHub main 基线 10941f6](https://github.com/Yuon0011/-/tree/10941f6a9200e60e2430353ac518901f3e4ff4c7) 已有 AI 处理和单方案算法，但 platform 下只有 adjust.html。README 的团队与灵感入口缺失，规划比较服务也未合入。

[团队分支 e7710e5](https://github.com/Yuon0011/-/tree/e7710e5eaccef995928254f778e4642fdc1ab930) 是 main 的直接后继，含预检、三策略规划、去重、AI 对接和四个页面。本版从该提交继续，复用本地 0a04ab0 的缺失页面和团队表单。保留原始 ALNS、效用函数和统一评价器。

## 逐项核对

| 环节 | 原有缺口 | 本版交付 | 后续任务 |
|---|---|---|---|
| 攻略与语义 | 页面缺失，同一地点的新值会覆盖旧值 | 接通文字与 PNG/JPEG OCR。按地点 ID 跨次去重，区分全名和别名。同一份攻略出现费用或时长冲突时清空该字段并警示。个人预算区间需要确认 | 增加异地同名候选、地图 POI 核验、置信度校准与真实截图错例。链接需补正文 |
| 协作 | 团队表单和脚本不匹配，原有投票混用示例计数 | 本机切换四位成员，逐人保存偏好和投票。冲突列出成员与来源，阻止提交并保留双方选择 | 接入团队、投票、行程的后端持久化、身份权限、版本冲突和跨设备同步 |
| 规划 | 前端只请求单方案，团队分支请求样例六维中文键乱码 | 默认请求三策略，去重保留标签。对照费用、交通、等待、个人分数、平均与最低分。部分成功保留结果。修复样例键名并核对浏览器结果 | 真实用餐时段、更多餐厅、个体支付上限、交通方式与忌口约束、多人实测。喜欢和保留目前只统计支持度 |
| 导览 | 导览 HTML 缺失，切换路线后易回到静态样例 | 跟随选中或调整后的路线，显示前后站、资料出处、提问、语音输入和播报。修改有效条件后重开旧结果会提醒重算 | 扩充 11 个成都地点的可追溯资料，实测语音、时长、远程模型忠实度和模型差异。当前三档按片段数控制 |
| 动态调整 | 预设事件与实算路线相互独立 | 实算结果支持增删、移位、临时关闭。同类替代优先最低分，其次平均分与低费用。若无替代则尝试跳过，必去站需重新协商。核对后才应用 | 接入实时天气、延误和闭馆，按实际完成进度、预订、已支付费用锁定行程。预设事件页仍为模拟 |
| 数据与记录 | 示例地图、价格和游记不能反映实际行程 | 实算页标注模拟性质，站点示意随路线更新，门票按人、餐费按人数、交通按团队核算 | 由数据组补齐数据来源、授权范围与更新时间。行后真实轨迹、照片归档、分享权限属拓展 |

## 复现实验

使用 Python 3.10 以上版本，推荐 3.12。在解压后的项目根目录运行以下命令。仅 OCR 需要安装额外 Python 依赖。

```powershell
python -m pip install -r shixing_ai/requirements-ocr.txt
$env:SHIXING_TEST_FONT = "C:/Windows/Fonts/msyh.ttc"
python -m unittest discover -s tests -v
python -m examples.validate_v02
python -m shixing_ai.evaluate
python -m shixing_algorithms.mvp_server --port 8000
```

在 Windows 下可用已安装的其他中文字体替换示例路径。不设置字体时会跳过像素 OCR 用例。联调入口为 http://127.0.0.1:8000/platform/team.html 。新浏览器配置中保留四人初始偏好，08:30 出发、22:30 前回酒店，默认 seed 为 7，各策略最多 200 轮、3 秒，总限时 9 秒。示例为周六，营业跨夜只计算到当天结束。

若要自动操作网页，在另一终端使用 Node.js、playwright-core 和 Microsoft Edge。QA 依赖只用于测试。

```powershell
npm install --no-save --package-lock=false playwright-core
node tests/platform_browser.cjs http://127.0.0.1:8000
node tests/report_browser.cjs http://127.0.0.1:8000 validation
```

### 实算结果

金额在接口中使用整数分，页面按元显示。平均与最低分为兴趣匹配指标。默认两条路线均含人民公园、武侯祠、东郊记忆、九眼桥和建设巷，末五站顺序一致，返程时间 21:28。

| 策略 | 首站 | 团队费用 | 交通 / 等待 | 林之遥 | 陈屿 | 苏满 | 周野 | 平均 | 最低 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| 均衡与平均分优先 | 宽窄巷子 | 394 元 | 122 / 26 分钟 | 0.750 | 0.250 | 0.750 | 0.500 | 0.5625 | 0.2500 |
| 最低分优先 | 四川博物院 | 394 元 | 122 / 26 分钟 | 0.583 | 0.333 | 0.583 | 0.417 | 0.4792 | 0.3333 |

两条路线均为门票 200 元、餐饮 140 元、交通 54 元。选择第二条路线后，陈屿的得分提高约 0.083，团队平均分下降约 0.083。若按附录 A.1 排除宽窄巷子后重新全局求解，最低分优先仍是四川博物院开头的 394 元方案，均衡和平均分优先则改为含玉林路的 408 元方案。请同时记录策略名称。

### 异常与验收

| 条件 | 实测表现 |
|---|---|
| 预算 200 元 | 预检已证明必要费用至少 340 元，缺口至少 140 元。计划书附录 A.3 记载的超时属于旧版行为，建议采用第四章的预检表述 |
| 预算 339 元 | 先报告门票与餐费下限，缺口至少 1 元。该差额未含交通 |
| 预算 340 元 | 四个必去景点和至少一个餐厅，需要至少六段交通。每段至少 5 元，含交通至少 370 元，缺口至少 30 元。370 元并不保证可行 |
| 预算 370 元，时间限额 0.0001 秒 | SEARCH_TIMEOUT，允许重试，不能由此断言无解。计时粒度和不可中断的单步操作可能使墙钟时间超过限额 |
| 两个站各需 60 分钟且都仅有同一 90 分钟窗口 | 均衡搜索遍历完全部顺序，返回 PROVEN_INFEASIBLE 和 EXHAUSTED_ORDERS |
| 同一地点必去与排除冲突 | 页面保留双方记录并阻止提交，修改冲突后恢复规划 |
| 上报宽窄巷子临时关闭 | 建议改去四川博物院，其余五站顺序保持，确认后导览切换。无可行调整时保留原方案 |

代码用例 `examples/validate_v02.py` 独立复核每段交通、费用、营业时间、等待、得分汇总和必去排除约束。默认样本和模拟事件仅用于回归测试，不能推导真实路线质量、平均耗时或 P95。

## 接口调用示例

```powershell
$api = "http://127.0.0.1:8000/api/v1/plans"
$req = Get-Content -Raw -Encoding utf8 examples/chengdu_full_request.json | ConvertFrom-Json
$req | Add-Member -NotePropertyName comparison -NotePropertyValue @{ strategies = @("balanced","mean","min"); seed = 7; max_iterations = 200; strategy_time_limit = 3; total_time_limit = 9 }
$result = Invoke-RestMethod "$api/compare" -Method Post -ContentType "application/json; charset=utf-8" -Body ($req | ConvertTo-Json -Depth 20)
$result.plans | Select-Object strategyLabels,meanSatisfaction,minimumSatisfaction,travelMinutes
$req | Add-Member -NotePropertyName order -NotePropertyValue $result.plans[0].route.order
$req | Add-Member -NotePropertyName closedPlaceId -NotePropertyValue "kuanzhai"
Invoke-RestMethod "$api/preview" -Method Post -ContentType "application/json; charset=utf-8" -Body ($req | ConvertTo-Json -Depth 20) | ConvertTo-Json -Depth 20
```

接口统计与数据边界见 [多策略服务说明](planner_product_api.md)、[成员 D 说明](../shixing_ai/README.md) 和 [页面说明](../platform/README.md)。未配置远程模型时，讲解使用本地知识条目。浏览器的语音识别可能需要联网和麦克风授权，文字提问会保留。
