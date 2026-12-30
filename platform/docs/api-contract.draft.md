# 拾行 AI 前端联调接口 · 建议稿 v0.1

> 状态：**待组内确认**，不是最终后端协议。  
> 目的：先固定前端需要的字段，避免交通、数据、算法、AI 各自设计一套无法对接的 JSON。  
> AI 接口由 `assets/js/services/ai.js` 对接，规划由 `assets/js/services/planning.js` 对接，默认 POST `/api/v1/plans/compare`，单策略兼容 POST `/api/plan`。
> 原型实际可用的接口和错误状态见[联调记录](../../docs/report-v02.md)。多方案沿用算法侧的 status、plans 和 strategyRuns，独立于下文的通用响应建议。团队、行程存储和邀请仍为本机演示。

## 1. 通用约定

- Base URL：`/api/v1`
- 编码：UTF-8
- 字段命名：`camelCase`
- 日期：`YYYY-MM-DD`
- 时间：`HH:mm`
- 带时区时间：ISO 8601，例如 `2026-12-18T08:30:00+08:00`
- 金额：统一用 **分** 表示，字段名以 `Cents` 结尾，避免浮点误差。例如 `63800` 表示 `¥638.00`。
- ID：字符串，建议加业务前缀，例如 `trn_`、`place_`、`plan_`、`day_`、`act_`、`usr_`。
- 列表接口统一返回 `items` + `total`。
- 模拟数据统一带 `meta.source = "mock"`，方便前端显示「示例数据」。

### 成功响应

```json
{
  "success": true,
  "requestId": "req_20261210_0001",
  "data": {},
  "meta": {
    "source": "mock",
    "generatedAt": "2026-12-10T12:00:00+08:00"
  }
}
```

### 失败响应

```json
{
  "success": false,
  "requestId": "req_20261210_0002",
  "error": {
    "code": "PLAN_NOT_FOUND",
    "message": "没有找到这条路线",
    "details": {
      "planId": "plan_missing"
    }
  }
}
```

HTTP 状态码继续使用：`200` 成功、`201` 创建、`400` 参数错误、`403` 无权限、`404` 不存在、`409` 冲突、`500` 服务错误。

---

## 2. 通用数据模型

### Member

```json
{
  "id": "usr_001",
  "name": "林之遥",
  "role": "owner",
  "online": true,
  "initial": "遥",
  "avatarColor": "amber"
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `role` | string | `owner` / `editor` / `viewer` / `invited` |
| `online` | boolean | REST 可省略，WebSocket 推送在线状态；前端默认 `false` |
| `initial` | string? | 可选；没有时前端取名字首字 |
| `avatarColor` | string? | 可选；前端使用自己的色板 |

### TransportOption

```json
{
  "id": "trn_g8502",
  "mode": "train",
  "operator": "复兴号",
  "code": "G8502",
  "from": {
    "city": "北京",
    "station": "北京南",
    "code": "BJS",
    "time": "2026-12-18T08:30:00+08:00"
  },
  "to": {
    "city": "厦门",
    "station": "厦门北",
    "code": "XMN",
    "time": "2026-12-18T11:18:00+08:00"
  },
  "durationMinutes": 168,
  "priceCents": 65400,
  "currency": "CNY",
  "tags": ["二等座有票", "充电插座"],
  "recommended": true,
  "direct": true,
  "bookingUrl": null
}
```

- `mode`：`train` / `flight`
- `priceCents`：单成人价格，不含儿童票、手续费
- `direct`：是否直达；`false` 时前端可展示「经停 / 中转」
- `bookingUrl`：暂时为 `null`，真实下单链接接入后再填

### Place

```json
{
  "id": "place_tea_house",
  "name": "人民公园 · 鹤鸣茶社",
  "city": "成都",
  "categories": ["city", "culture"],
  "summary": "竹椅一摆，盖碗茶一冲。成都的下午，就该在这里被浪费掉。",
  "location": {
    "lat": 30.6574,
    "lng": 104.0551,
    "distanceKm": 1.2
  },
  "rating": 4.8,
  "recommendedDurationMinutes": 120,
  "priceCents": 1800,
  "tags": ["本地人常去"],
  "image": "assets/img/feature-tea.svg"
}
```

- `categories`：`nature` / `culture` / `city` / `family` / `food`
- `distanceKm`：相对当前城市的展示距离；后端可返回计算后的值
- `image`：相对路径或 CDN URL；前端会做本地兜底

### Plan / Day / Activity

```json
{
  "id": "plan_chengdu_001",
  "title": "成都，绕进巷子吃四天",
  "destination": "成都",
  "region": "四川",
  "status": "planning",
  "startDate": "2026-12-18",
  "endDate": "2026-12-21",
  "daysCount": 4,
  "nights": 3,
  "members": [
    {
      "id": "usr_001",
      "name": "林之遥",
      "role": "owner",
      "online": true
    }
  ],
  "budget": {
    "currency": "CNY",
    "transportCents": 120000,
    "stayCents": 80000,
    "foodCents": 42000,
    "ticketCents": 26000,
    "people": 2
  },
  "checklist": [
    {
      "id": "chk_id_card",
      "label": "带好身份证和学生证",
      "done": true
    }
  ],
  "days": [
    {
      "id": "day_001",
      "date": "2026-12-18",
      "title": "抵达成都 · 老城慢游",
      "activities": [
        {
          "id": "act_001",
          "time": "09:10",
          "durationMinutes": 30,
          "type": "transit",
          "title": "成都东站 → 春熙路",
          "note": "高铁 G8502 到站后坐地铁 2 号线。",
          "location": "成都东站",
          "tag": "已订票",
          "confirmed": true
        }
      ]
    }
  ],
  "tip": "12 月的成都湿冷，带一件防风外套。",
  "createdAt": "2026-12-01T10:00:00+08:00",
  "updatedAt": "2026-12-10T12:00:00+08:00"
}
```

- `status`：`draft` / `planning` / `soon` / `done`
- `Activity.type`：`spot` / `food` / `transit` / `stay`
- `Activity.time`：`HH:mm`
- `Activity.confirmed`：是否已订票 / 已预约
- `Day.date`：ISO 日期；前端负责生成 `12.18`、`周五` 等展示文本

---

## 3. 接口清单

### 3.1 交通查询

`POST /api/v1/transport/search`

请求：

```json
{
  "from": "北京",
  "to": "厦门",
  "date": "2026-12-18",
  "passengers": 2,
  "modes": ["train", "flight"],
  "directOnly": true,
  "departBefore": "12:00"
}
```

响应：`data.options` 为 `TransportOption[]`。

示例：[请求](examples/transport-search.request.json) · [响应](examples/transport-search.response.json)

### 3.2 周边地点

`GET /api/v1/places?city=成都&categories=nature,culture&q=青城&limit=20&offset=0`

响应：`data.items` 为 `Place[]`，`data.total` 为数量。

示例：[响应](examples/places.response.json)

### 3.3 创建路线

`POST /api/v1/plans`

请求：

```json
{
  "destination": "泉州",
  "startDate": "2027-02-10",
  "daysCount": 5,
  "company": "together",
  "style": "轻松漫游"
}
```

响应：`data` 为完整 `Plan`。

示例：[请求](examples/plan-create.request.json) · [响应](examples/plan.response.json)

### 3.4 获取 / 更新路线

- `GET /api/v1/plans/{planId}` → `data` 为 `Plan`
- `PATCH /api/v1/plans/{planId}` → 请求体只需传要修改的字段
- `POST /api/v1/plans/{planId}/activities` → 新增安排
- `DELETE /api/v1/plans/{planId}/activities/{activityId}` → 删除安排

新增安排请求：

```json
{
  "dayId": "day_001",
  "activity": {
    "time": "18:20",
    "durationMinutes": 60,
    "type": "food",
    "title": "西街 · 吃一碗面线糊",
    "note": "加一份醋肉。",
    "location": "西街",
    "tag": "刚加入",
    "confirmed": false
  }
}
```

### 3.5 邀请成员

`POST /api/v1/plans/{planId}/invites`

```json
{
  "role": "editor",
  "expiresInHours": 72
}
```

响应：

```json
{
  "inviteId": "inv_001",
  "url": "https://shixing.travel/join/inv_001",
  "role": "editor",
  "expiresAt": "2026-12-13T12:00:00+08:00"
}
```

### 3.6 AI 讲解（可选，给 AI 模块）

`POST /api/v1/ai/narration`

请求：

```json
{
  "planId": "plan_chengdu_001",
  "dayId": "day_001",
  "city": "成都",
  "tone": "轻松、具体、不要导游腔",
  "context": {
    "activities": ["人民公园 · 鹤鸣茶社", "武侯祠"],
    "food": ["红油抄手", "甜水面"]
  }
}
```

响应：

```json
{
  "text": "今天不赶路。先在人民公园把一杯茶喝到没味，再慢慢绕去武侯祠看竹影。",
  "highlights": ["盖碗茶", "红墙竹影"],
  "sources": []
}
```

示例：[请求](examples/ai-narration.request.json) · [响应](examples/ai-narration.response.json)

---

### 3.7 成员 D 的联调扩展

讲解沿用 3.6 和现有示例的成功信封，text、highlights、sources 放在 data 内。
context 可选字段包括 interests、mode、question、previous、next。示例资料标明 meta.source 为 mock。

| POST | 请求字段 | 成功响应 data |
| --- | --- | --- |
| `/api/v1/ai/parse` | city 和 text 或 imageBase64 二选一 | items、total、text、inputType、warnings |
| `/api/v1/ai/preferences` | city、memberId、text | member、budgetCents、required、excluded、pace、transport、avoid、warnings |

解析用 [请求](examples/ai-parse.request.json) 和 [响应](examples/ai-parse.response.json) 联调。
偏好用 [请求](examples/ai-preferences.request.json) 和 [响应](examples/ai-preferences.response.json) 联调。
字段限制、知识来源和 C 组映射见 [成员 D 运行说明](../../shixing_ai/README.md)。

## 4. 前端字段适配

联调时前端会新增一层 `assets/js/services/api.js`，把接口数据转换成当前页面使用的结构；页面组件不需要全部重写。

| 当前前端字段 | 接口字段 | 说明 |
| --- | --- | --- |
| `plan.days[].items` | `days[].activities` | 适配器负责改名 |
| `plan.days[].tabDate` / `dateLabel` / `weekday` | 由 `day.date` 计算 | 不在接口里重复存展示文本 |
| `budget.transport` 等（元） | `budget.transportCents` 等（分） | 适配器除以 100 |
| `price`（元） | `priceCents`（分） | 适配器除以 100 |
| `tag` / `tagType` | `tag` + 可选 `tagType` | 前端决定颜色 |
| `online` | 可由 WebSocket 覆盖 | REST 只作初始值 |
| `samplePlans` | `GET /plans/{id}` | 联调时替换本地数据源 |
| `buildOptions()` | `POST /transport/search` | 仅替换数据来源，不动 UI |
| 静态地点卡片 | `GET /places` | 仅替换数据来源，不动 UI |

## 5. 模块边界

- **前端负责**：页面、样式、交互、路由、示例数据、接口适配层。
- **暂不修改**：数据组、算法组、AI 组各自的核心模块。
- 联调前前端保持零依赖、可独立运行；联调时通过 `services/api.js` 接入，不把后端逻辑写进页面脚本。
- 接口字段需要调整时，先在组内更新本文件并确认版本，避免各模块自行改字段。

## 6. 待确认问题

1. 金额是否统一用「分」？如果后端已经统一为元，前端适配层做转换。
2. 路线状态是否采用 `draft / planning / soon / done`？
3. 多人协作的实时通道使用 WebSocket 还是 SSE？
4. AI 讲解由前端直接调 AI 服务，还是统一经过业务后端？
5. 图片字段使用相对路径还是对象存储 URL？

---

版本：v0.1 · 2026-12-10  
维护：前端模块
