# 拾行 AI · 旅行计划前端原型

> 绕一点，才算到过。  
> 全国软件创新大赛参赛项目 · 前端模块

拾行 AI 是一个面向年轻旅行者的旅行计划与协同工具。本模块完成了完整的前端界面与可交互原型：可以浏览首页、查看/新建路线、查询交通、探索周边与美食、进入协同路线详情并邀请同伴。所有票务、景点、预算与成员信息均为本地演示数据，不连接后端。

项目名称、定位与功能范围以组内《拾行 AI 初步想法》为准，本前端统一使用“拾行 AI”。视觉上把最初的暖米色、衬线字、手绘明信片改造成城市交通指示牌式的钴蓝 / 信号橙 / 荧光黄系统。正式参赛或上线前，仍建议再完成一次名称和商标检索。

## 独立运行

### 环境与依赖

- 运行时依赖：**无**。没有 npm 包、框架、构建步骤或外部 CDN。
- 浏览器：最新版 Chrome / Edge（使用原生 CSS `mix-blend-mode`、`dialog`、`localStorage`）。
- 可选服务：任意静态 HTTP 服务器；也可以直接以 `file://` 打开。
- 不需要启动后端；当前全部数据为前端模拟数据。

### 启动方式

直接双击 `index.html` 即可。

如果使用本地静态服务器：

```powershell
python -m http.server 8080
# 或
npx serve .
```

然后访问 `http://localhost:8080`。

### 输入与输出

- **输入**：页面交互（表单、筛选、收藏、新建路线、添加安排）、浏览器 `localStorage` 中的演示数据。
- **输出**：本地生成的路线对象、筛选结果、收藏状态和演示交通选项；没有网络请求。
- **接口示例**：见 [`docs/api-contract.draft.md`](docs/api-contract.draft.md) 与 [`docs/examples/`](docs/examples)。
- 当前前端使用内存/本地存储模拟接口，联调时由 `assets/js/services/api.js` 做适配，不改页面组件。

## 模块边界

本仓库只负责**前端展示与交互**：

- 负责：HTML 页面、CSS 视觉、共享布局、页面脚本、演示数据、前端接口适配。
- 不负责：交通/景点真实数据、路线算法、AI 讲解、账号与协作后端。
- 不修改其他成员负责的数据、算法、AI 核心模块。
- 联调前保持独立运行；联调后只通过统一 JSON 契约通信。

## 统一 JSON 接口

为了避免交通、数据、算法、AI 各自设计不同字段，前端整理了一份**待组内确认**的建议稿：

- 接口与字段说明：[`docs/api-contract.draft.md`](docs/api-contract.draft.md)
- 输入输出示例：
  - [交通查询请求](docs/examples/transport-search.request.json) / [响应](docs/examples/transport-search.response.json)
  - [周边地点响应](docs/examples/places.response.json)
  - [创建路线请求](docs/examples/plan-create.request.json) / [路线响应](docs/examples/plan.response.json)
  - [AI 讲解请求](docs/examples/ai-narration.request.json) / [响应](docs/examples/ai-narration.response.json)
  - [错误响应](docs/examples/error.response.json)

约定要点：

- Base URL：`/api/v1`
- 字段：`camelCase`，UTF-8
- 日期：`YYYY-MM-DD`；时间：`HH:mm`；带时区时间：ISO 8601
- 金额：统一用 `*Cents` 整数，避免浮点误差
- 成功：`{ success, requestId, data, meta }`
- 失败：`{ success, requestId, error: { code, message, details } }`
- 模拟数据：`meta.source = "mock"`

> 这是前端建议稿，最终字段以组内确认版本为准；确认后前端再补 `services/api.js` 适配层。

## 页面预览

首页：

<img src="screenshots/home.png" alt="拾行 AI 首页预览" width="820">

协同路线详情：

<img src="screenshots/plan.png" alt="拾行 AI 协同路线详情预览" width="820">

登录：

<img src="screenshots/login.png" alt="拾行 AI 登录页预览" width="820">

注册：

<img src="screenshots/register.png" alt="拾行 AI 注册页预览" width="820">

更多预览图见 `screenshots/`：`trips.png`、`transport.png`、`explore-full.png`、`new-trip.png`、`login.png`、`register.png`、`mobile-home.png`、`mobile-plan.png`、`mobile-explore.png`、`mobile-modal.png`。

## 页面结构

每个页面都是独立的 HTML 文件，不再把全部视图塞在一个 `index.html` 里：

| 页面 | 文件 | 主要入口 |
| --- | --- | --- |
| 首页 | `index.html` | 顶部导航、Logo、移动端「首页」 |
| 我的路线 | `trips.html` | 顶部「我的路线」、首页「全部路线」、移动端「路线」 |
| 交通查询 | `transport.html` | 顶部「交通」、首页「火车 · 机票」、移动端「交通」 |
| 周边探索 | `explore.html` | 顶部「探索」、首页「周边好去处 / 当地味道」、移动端「探索」 |
| 协同路线 | `plan.html?id=...` | 任意路线卡片、首页「一起规划」 |
| 登录 | `login.html` | 顶部「登录」、未登录时的账号入口 |
| 注册 | `register.html` | 登录页「注册一个」、顶部「注册」 |

示例路线：

- `plan.html?id=chengdu`：成都 4 天 3 晚，多人协作、预算、清单完整的样板
- `plan.html?id=xiamen`：厦门 3 天 2 晚
- `plan.html?id=dali`：大理 4 天灵感草稿
- 新建的路线会生成自己的地址，例如 `plan.html?id=trip-xxxx`

页面之间使用普通链接跳转，浏览器前进/后退、单独收藏某个页面、直接打开链接都可以正常工作。

## 登录与账号（演示）

前端补了登录 / 注册两个独立页面，把「谁在规划这条路线」这条线索接起来。账号状态只写在本机 `localStorage`，不连接任何真实认证服务。

| 页面 | 文件 | 说明 |
| --- | --- | --- |
| 登录 | `login.html` | 手机号或邮箱 + 密码、记住设备、找回密码弹窗、演示账号一键进入 |
| 注册 | `register.html` | 昵称、手机号、演示验证码、密码强度提示、协议勾选，右侧通行证实时预览 |

- 演示账号：`demo@shixing.ai` / `123456`，也可以直接点「用演示账号直接进入」。
- 注册验证码由前端生成，点「获取验证码」后直接显示在页面上，并带 60 秒重发倒计时。
- 登录成功后，页头从「登录 / 注册」变成头像菜单（我的路线、收藏的周边、退出登录），首页问候也换成当前昵称。
- 登录状态和草稿一样只存在本机；清空浏览器站点数据即回到未登录状态。
## 目录与架构

```text
platform/
├─ index.html                  # 首页
├─ trips.html                  # 我的路线
├─ transport.html              # 交通查询
├─ explore.html                # 周边探索
├─ plan.html                   # 协同路线详情
├─ login.html                  # 登录
├─ register.html               # 注册

├─ assets/
│  ├─ css/
│  │  ├─ styles.css            # 结构、通用组件、导航、首页、弹窗基础样式
│  │  ├─ pages.css             # 我的路线 / 交通 / 探索 / 协同详情结构样式
│  │  ├─ responsive.css        # 桌面 / 平板 / 手机断点
│  │  └─ brand.css             # 拾行 AI 品牌视觉层：颜色、字体、网格、硬投影、图片双色调
│  │  └─ auth.css              # 登录 / 注册 / 通行证样式
│  ├─ js/
│  │  ├─ shared/
│  │  │  ├─ utils.js           # 日期、金额、存储、Toast、复制、弹窗等工具
│  │  │  ├─ data.js            # 示例路线、城市代码、状态与预算配置
│  │  │  ├─ trip-store.js      # 路线读写、本地草稿、路线卡片模板
│  │  │  ├─ session.js         # 演示登录状态（本机 localStorage）
│  │  │  └─ layout.js          # 共享导航、页脚、图标库、新建路线弹窗

│  │  └─ pages/
│  │     ├─ home.js            # 首页问候与草稿卡片
│  │     ├─ trips.js           # 路线列表与状态筛选
│  │     ├─ transport.js       # 交通查询与结果渲染
│  │     ├─ explore.js         # 探索筛选、搜索、收藏
│  │     ├─ plan.js            # 协同路线编辑
│  │     └─ auth.js            # 登录 / 注册 / 找回密码
│  └─ img/                     # 本地 SVG 插画与 favicon
├─ docs/
│  ├─ api-contract.draft.md    # 待确认的统一 JSON 接口
│  └─ examples/                # 请求 / 响应示例
├─ screenshots/                # 交付预览图
└─ README.md
```

### 为什么采用多页面 + 共享布局

原型阶段把所有内容放在单个 `index.html` 里确实更快，但页面一多，HTML、弹窗和页面脚本会混在一起，无法按页面分工，也不方便定位问题。现在拆成五个独立页面，每个页面只保留自己的内容；共用部分由 `layout.js` 统一注入：

- 导航、页脚、移动端底部导航、图标库和新建路线弹窗只维护一份。
- 每个页面只需要在 `<body>` 上写 `data-page="trips"` 之类的标记，共享导航会自动高亮。
- 页面脚本只处理自己页面的交互，不包含其他页面的逻辑。
- 没有构建步骤，仍然可以直接双击 HTML 预览，适合比赛现场演示。

后续如果团队引入 Vue / React，也可以按现有页面和模块一一映射，不需要重新梳理业务。

### 新增一个页面时

1. 在根目录新建 `xxx.html`，保留 `<main>`、共享脚本引用，并设置 `<body data-page="xxx">`。
2. 到 `assets/js/shared/layout.js` 的导航/页脚模板中加入入口，改一处即可全站生效。
3. 新建 `assets/js/pages/xxx.js`，只写这个页面的交互；通用工具直接使用 `window.SX.utils`。
4. 页面专属样式追加到 `assets/css/brand.css` 对应分区，结构规则放进 `pages.css`，响应式规则放进 `responsive.css`。
5. 如果需要新的共享数据，放进 `assets/js/shared/data.js`，不要在页面脚本里重复维护。

## 已实现的前端交互

- **多页面导航**：五个独立页面、共享导航高亮、移动端底部导航。
- **登录 / 注册**：独立页面、字段级校验、密码显示切换、密码强度提示、演示验证码倒计时、找回密码弹窗、演示账号一键进入。
- **账号状态**：登录后页头显示头像菜单与退出登录，首页问候换成当前昵称；未登录时页头显示「登录 / 注册」。
- **新建路线**：选择目的地、日期、天数、独行/同行、旅行风格，生成逐日路线草稿。
- **本地持久化**：新建路线、示例路线的编辑、添加的安排、勾选清单都会保存在 `localStorage`；跨页面和刷新后仍可恢复。清空浏览器站点数据即可恢复初始演示。
- **协同路线编辑**：切换日期、添加/删除安排、按时间顺路排序、勾选出发清单、复制协作链接、邀请弹窗。
- **交通查询**：火车/飞机切换、城市交换、日期与乘客选择、最近路线、演示车次/航班结果、按价格排序、加入候选、上午班次过滤。
- **周边探索**：兴趣标签筛选、关键词搜索、收藏地点（本地保存）、美食区块。
- **预算反馈**：路线预算环图、分类明细、人均金额随当前路线数据更新。
- **人性化细节**：按时段问候、响应式布局、键盘 `/` 聚焦搜索、弹窗焦点管理、Toast 提示、`prefers-reduced-motion` 适配、移动端安全区适配。

## 演示边界（重要）

这是比赛作品的前端原型，以下内容尚未接入真实服务：

- 火车票、航班、余票与价格为**模拟数据**，页面内已明确标注「演示数据」。
- 周边景点、美食、评分、距离、预算、成员在线状态均为静态演示内容。
- 邀请链接使用虚构域名 `shixing.travel`，不会真正发送邀请或创建协作房间。
- 账号登录是**本地演示**：不校验真实密码、不发短信、不上传账号信息，清空站点数据即可重置；支付、地图、真实天气、后端同步仍未实现。

## 命名与视觉方向

**拾行 AI**：名称与宣传语取自组内《拾行 AI 初步想法》——“把收藏变成路线，让每一段旅程都有故事”。本仓库只承担前端展示，名称统一使用“拾行 AI”。

- 风格关键词：城市交通指示牌、瑞士海报、路线编号、独立杂志。
- 主色：钴蓝 `#2947FF`；强调色：信号橙 `#FF4D00`；辅助色：荧光黄 `#D8FF3E`；底色：冷灰白 `#F2F4EE`。
- 字体：全站统一使用 `Noto Sans SC` 无衬线字体，标题用 800–900 字重和收紧字距，不使用衬线体。
- 结构：所有卡片、按钮、弹窗使用细黑边框 + 硬投影 + 小圆角，形成“贴纸 / 票据 / 站牌”的印刷感。
- 图片：本地手绘 SVG 统一经过灰度 + 正片叠底的双色调处理，分别落在钴蓝、信号橙、荧光黄底色上。
- 动效：轻微的位移和硬投影变化，避免柔和的漂浮与渐变。
- 品牌层独立放在 `assets/css/brand.css`，结构样式与品牌样式分离；后续换色或换主题只需要改这一层。

## 后续联调顺序

1. 组内确认 [`docs/api-contract.draft.md`](docs/api-contract.draft.md) 的字段和金额单位。
2. 前端补 `assets/js/services/api.js`，把 `buildOptions`、`getPlan`、`persist`、静态地点卡片切到接口。
3. 数据组提供交通 / 地点 mock JSON，算法组提供路线草稿，AI 组提供讲解文本。
4. 先接只读接口，再接新建/保存，最后接 WebSocket/SSE 在线状态。
5. 保留 `meta.source = "mock"` 直到真实数据稳定，页面上的「演示数据」标识不提前移除。

## 联调建议

- 前端继续只改自己的页面、样式、脚本和 `services` 适配层。
- 其他模块如需改前端展示，请先提接口字段变更，不要直接改 `assets/js/shared`。
- 每次接口变更同步更新 `docs` 示例，避免口头约定。
- 功能验收以「独立打开页面可用」和「JSON 示例可被前端转换」两条为准。

---

© 2026 拾行 AI · 前端模块，仅用于比赛展示。
