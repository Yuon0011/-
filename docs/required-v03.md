# 五项必做功能联调

Python 3.10+，标准库含 SQLite。OCR 可选安装方式见根 README。单机模式不需要账号或外部模型。启动后访问 /platform/team.html。只在可信局域网演示，跨设备可用 python -m shixing_algorithms.mvp_server --host 0.0.0.0 --port 8000，队友访问同一服务器局域网地址。无 TLS 或公开注册系统，不要公网裸露。麦克风请使用 localhost 或 HTTPS。

## 协作
团长创建房间，队友输入邀请码，依次占用四个预置身份。未加入的席位仍参与计算并使用示例偏好。提交自己的偏好和投票后，团长生成并选定方案，点击发布当前路线。其他页面每三秒检查更新。编辑器打开或有本地草稿时先提示，手动载入会丢弃草稿。变更偏好或投票会撤销已发布路线。成员凭证保存在本机，公用设备请用临时浏览器配置。没有退席、凭证挂失和自动清理功能。

POST /api/v1/rooms 使用 JSON。创建请求 {"action":"create"}，加入请求 {"action":"join","code":"邀请码"}。响应字段 code、seat、token、count、version、prefs、ballots、plan。后续 read、save、publish 都带 code 和个人 token，写操作另带最新 version。示例：

```json
{"action":"save","code":"邀请码","token":"自己的凭证","version":2,"prefs":{"budget":500,"interests":["摄影"]},"votes":{"jinli":"like"}}
```

成功返回更新后的全量房间和自己的凭证，其他人的凭证不下发。403 表示身份或权限不符，409 表示过期或已满。发布由 m1 传 plan（页面当前选中方案及 snapshot）。服务器存储团长的方案快照，不独立重算。SQLite 默认在用户主目录 .shixing-rooms.sqlite3，可设置 SHIXING_DB 指定文件。仅保留最新状态。

## 规划和调整
原有请求继续有效。新增字段如下。

- constraints.splitEqually 为 true 时，members 各填 limitCents（分）。团队上限取原预算与最低个人上限乘人数的较小值；分摊余数按最高个人份额向上取整。喜欢票在该成员权重中新增对应地点维度，其他地点该维度为零。保留中立。
- constraints.mealWindow 可选 auto、lunch 或 dinner。示例只有一处用餐点，每次安排一餐。constraints.dietary 列出的忌口必须由餐厅 confirmedAvoid 覆盖。页面勾选仅代表人工确认，不提供食品安全保证。
- 团队页可导入交通 JSON，取 examples/chengdu_full_request.json 中 travel 对象并补 source 字符串。times 为分钟，costs 为团队费用分，需包含 hotel 和所有候选地点的有向边。导入不自动联网。
- /api/v1/plans/preview 可传 progress，例如 {"completed":["kuanzhai"],"starts":[530],"now":655,"optimize":true}，时间按当天零点后分钟计，实际应使用当前路线返回的 start。完成列表必须为 order 前缀。从最后完成地点出发，延误计为等待；剩余原站最多检查 720 种排列，按交通加等待、成本排序。临时关闭单独做同类替换。原价格保持，未接 GPS、实际支付或预约系统。确认应用后由团长重新发布。
- 同名地点按成都库和部分异地前缀过滤，否定及忌口采用规则，需人工确认。讲解按 15、35、60 秒目标取完整句子，语速由本机合成结束事件估算；首句过长可能超出目标。模型配置见 shixing_ai/README.md。

## 复测
在仓库根目录执行 python -m unittest discover -s tests 和 python -m examples.validate_v02。另开终端，安装 playwright-core 并确保 Edge 可用，启动上述服务后分别执行 node tests/report_browser.cjs 和 node tests/rooms_browser.cjs。后者在独立浏览器上下文模拟两个成员，会写入测试房间，建议指定独立 SHIXING_DB。python -m shixing_ai.evaluate --models 输出 skipped 时不能算作真实模型验证。
