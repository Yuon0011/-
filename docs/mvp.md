# 产品 MVP 演示

本 MVP 用 Python 标准库提供一个可本地运行的旅游规划演示：后端接收统一 JSON 请求，调用已有 `plan_trip_json()`，前端展示推荐地点、路线、时间、费用和成员满意度。

## 启动

在项目根目录执行：

```powershell
python -m shixing_algorithms.mvp_server
```

浏览器打开 <http://127.0.0.1:8000/>。停止服务使用 `Ctrl+C`。也可以指定端口：

```powershell
python -m shixing_algorithms.mvp_server --host 127.0.0.1 --port 8080
```

## 接口

### `GET /health`

返回：

```json
{"status": "ok", "service": "travel-planning-mvp"}
```

### `POST /api/plan`

请求体采用 `docs/service_api.md` 定义的统一 JSON 格式。成功的可行方案返回 HTTP 200；格式错误返回 HTTP 400；请求过大返回 HTTP 413。合法但无可行路线仍返回结构化结果，`success` 为 `false`，不会被伪装成 HTTP 层异常。

命令行调用示例：

```powershell
$body = Get-Content examples/mvp_demo_request.json -Raw
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/plan -Method Post `
  -ContentType 'application/json' -Body $body
```

Python 调用示例：

```python
import json
from urllib.request import Request, urlopen

payload = json.load(open("examples/mvp_demo_request.json", encoding="utf-8"))
request = Request(
    "http://127.0.0.1:8000/api/plan",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urlopen(request) as response:
    print(json.loads(response.read()))
```

## 演示数据

`examples/mvp_demo_request.json` 是明确标记的人工构造数据，包括两名成员、两个景点、两个餐厅、静态交通矩阵、预算和营业时间。没有抓取或接入未经授权的数据源。网页中的默认数据与该文件保持同一场景。

## 当前边界

- 服务使用标准库 `http.server`，仅用于本地演示；
- 没有认证、限流、数据库、异步任务和生产级日志；
- 服务不改变 `planner.py`、`plan_trip()` 或任何既有搜索策略；
- 生产部署时应由产品团队补充 HTTPS、访问控制、超时和资源隔离。
