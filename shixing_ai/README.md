## V0.5 新增接口与复测

保持 /api/v1/ai/ 下的 POST JSON 契约。示例请求体如下。

- graph 使用 {"placeId":"wuhou","relation":"related","query":"拍照","method":"hybrid"}。返回 edges 和 hits，包含片段来源及排序分。支持 keyword、vector、hybrid。关系可选 related、topic、tag、city，地点关联返回入边与出边。
- suggest 使用 {"city":"成都","name":"武侯词"}。候选包含 placeId、name、similarity、needsReview，需用户复核。
- parse 支持 {"city":"成都","images":["第一张的纯Base64","第二张的纯Base64"]}。最多五张，请求体合计不超过7 MiB。与 text、imageBase64 互斥。返回 pages，逐行包含 text 与 confidence。
- narration 的 context 可选 provider（default、local、qwen、deepseek）、history（本站最近问题数组）、profileInterests（无显式兴趣时使用）。追问承接最近的问题。浏览器保留本站最近三问，刷新即清除。默认沿用 SHIXING 配置。选定供应商时服务端读取对应 QWEN 或 DEEPSEEK 前缀。可选 QWEN_INPUT_PER_MILLION 和 QWEN_OUTPUT_PER_MILLION 等同币种费率。meta.usage 返回可用的输入输出 Token 及费用估值，缺少费率不计算费用。
- 修改 knowledge.json 后重启重建内存图和字符 TF-IDF 索引。图谱与知识均来自内部示例。没有独立向量数据库服务。

运行 python -m shixing_ai.benchmark。设置 SHIXING_TEST_FONT 为中文字体路径并安装 OCR 依赖后包含多图长截图测试。12 个开发样本首位命中数分别为关键词 8、向量 10、混合 12。两张合成图命中四个不同地点。[逐题结果](../docs/d05-results.json)。运行 python -m shixing_ai.evaluate --models 可另测外部模型。当前未配置，不能据模拟请求给模型排名。以下为早期版本的基础接口与样例。

# 拾行 AI · 成员 D

本模块把文字或截图中的成都地点匹配到规划 ID，从单个成员的描述提取兴趣、预算和地点约束。收到路线后，按站点检索本地资料，结合兴趣生成讲解并支持追问。默认使用本地规则和知识条目，配置模型后启用检索增强生成。

## 运行与联调

在仓库根目录执行，推荐 Python 3.12，最低 3.10。文字解析、偏好、知识检索、HTTP、模型客户端均使用标准库。中文 OCR 额外使用 RapidOCR、ONNX Runtime 和 Pillow。

```bash
python -m pip install -r shixing_ai/requirements-ocr.txt
python -m shixing_algorithms.mvp_server --port 8000
```

1. 进入 [灵感库](http://127.0.0.1:8000/platform/inspiration.html)，点击「填入示例」「开始解析」，或选择带文字的 PNG、JPEG 攻略。核对地点、费用与时长后加入灵感库。链接只标记来源，需附上正文。
2. 打开 [团队页](http://127.0.0.1:8000/platform/team.html)，选择成员，输入「预算 500 元，喜欢历史和拍照，必去武侯祠，不想爬山，坐地铁」。检查预览，确认后覆盖识别出的字段。收藏地点排在必去列表前面，可手动选择。
3. 点击「生成方案」。在单日结果底部进入「按本次路线听讲解」。切换地点、兴趣、讲解长度，输入「附近还有什么？」。播放使用浏览器的中文语音，进度为估计值。浏览器没有可用语音时可以阅读文本。
4. 只运行 D 的 HTTP 接口可执行 `python -m shixing_ai`，监听 127.0.0.1:8010。此模式仅需 shixing_ai 目录和其父目录，无需安装算法包。完整前端使用同源的 8000 服务。

## JSON 接口

采用 [v0.1 接口草案](../platform/docs/api-contract.draft.md) 和已有讲解样例。下例适用于 Windows PowerShell，独立模式将端口改为 8010。

```powershell
$api = 'http://127.0.0.1:8000/api/v1/ai'
foreach ($action in 'parse','preferences','narration') {
    $path = "platform/docs/examples/ai-$action.request.json"
    $body = [IO.File]::ReadAllBytes((Resolve-Path $path).Path)
    Invoke-RestMethod -Method Post -Uri "$api/$action" -ContentType 'application/json; charset=utf-8' -Body $body | ConvertTo-Json -Depth 12
}
```

| POST | 输入 | 输出 |
| --- | --- | --- |
| `/api/v1/ai/parse` | [文字](../platform/docs/examples/ai-parse.request.json) 或 city 与 imageBase64 | [地点列表](../platform/docs/examples/ai-parse.response.json) 按首次出现排序，别名去重。OCR 原文在 data.text 中 |
| `/api/v1/ai/preferences` | [单人描述](../platform/docs/examples/ai-preferences.request.json) | [偏好](../platform/docs/examples/ai-preferences.response.json) 含成员、分为单位的预算、必去与排除 ID |
| `/api/v1/ai/narration` | [原始请求](../platform/docs/examples/ai-narration.request.json) | [响应格式](../platform/docs/examples/ai-narration.response.json) 含 data.text、highlights、sources，来源指向本地知识节点 |

所有请求均为 UTF-8 JSON 对象，最大 7 MiB。成功返回 success、requestId、data、meta。示例库统一标注 source 为 mock，engine 标识 local、rapidocr、model 或 fallback。错误返回 success=false、requestId 和 error.code、message、details，参数错误 400，未知路径 404，缺少 OCR 依赖或内部故障 500。文档里的 ID 与时间为示例。

- parse 必须提供 city，text 与 imageBase64 二选一。正文最多 30000 字符。图片使用原始 Base64 字符串，去掉 data URL 前缀，解码后最多 5 MiB、1600 万像素、最长边 10000。模型在首次调用时加载。截图只在服务进程中解码、识别，支持印刷体攻略文字。空结果返回 warnings，未识别文字返回 OCR_EMPTY。价格和时长仅从地点后的显式表述抽取，缺失为 null，所有条目均标记 needsReview。同一地点出现不同费用或不同时长时，将相关字段置空，在 warnings 和该条目的 reviewReasons 中提示人工核验。
- preferences 每次传一个 memberId、city、text，描述最多 3000 字符。预算采用阿拉伯数字，支持小数。未识别或识别为团队预算时 budgetCents 为 null。多成员请分别调用。未识别到兴趣时请补选，避免全零权重进入 C。否定、歧义、忌口需人工核对。
- narration 必填 planId、dayId、city、tone、context.activities。地点可传名称、别名或 ID，按行程顺序排列。context.food、interests 为可选字符串数组，mode 取 short、standard 或 deep。question 用于追问，previous 与 next 表示上、下一站。每个数组最多 40 项。时效性问题和未知地点会提示核实。planId 与 dayId 用于标识，由调用方提供实际活动内容。

## 数据、算法与模型边界

[knowledge.json](knowledge.json) 按仓库 [studio.js](../platform/assets/js/shared/studio.js) 的 11 个成都地点整理和改写。节点以 id 标识，aliases 用于名称消歧，related 连接可关联游览的地点，notes 记录观察、历史、摄影、美食。关联边只提供游览建议。知识库为人工示例，开放时间、餐费和门票应由 B 核验。来源格式 knowledge.json#地点ID。新增地点时同步 C 的候选 ID 与前端字典。

D 输出的 member.id、member.weights 与规划端六个中文维度一致。前端确认后把 budgetCents 转成个人预算元，原有 planning.js 汇总为 constraints.budget（分），把必去项与投票合并成 required。成员确认后的排除地点和排除票合并为 excluded，发生冲突时列出双方并停止提交。节奏、交通、忌口暂作沟通提示。解析结果的费用不会覆盖算法输入。讲解从本标签页已计算的 route.order 读取前后站，独立打开导览使用示例顺序。

本地检索先限定城市和地点，再按兴趣、提问意图或关联边选片段。默认拼接原文。启用大模型需在启动服务前设置三个环境变量。

| 环境变量 | 内容 |
| --- | --- |
| SHIXING_CHAT_URL | 兼容 Chat Completions 的完整 HTTPS 接口 URL |
| SHIXING_MODEL | 已开通的 Qwen、DeepSeek 等文本模型标识 |
| SHIXING_API_KEY | 服务端密钥，仅在运行环境设置 |

启用后会把入选的知识片段、语气、问题和模式发送给指定服务。浏览器和仓库均无需密钥。响应需包含按顺序排列的地点全名。服务超时、格式异常或基本校验未通过会回退本地讲解。校验覆盖地点顺序和部分动态数字信息，生成内容仍需人工核验。模型选型以中文讲解质量、事实忠实度、响应时间和可用性为准。OCR 独立使用本机 CPU，便于离线测试。

## 测试和效果评估

```bash
python -m unittest discover -s tests -q
python -m shixing_ai.evaluate
```

测试识别真实像素需要安装 OCR 依赖，并在执行测试前指定中文字体。在 Windows PowerShell 可设置 `$env:SHIXING_TEST_FONT='C:/Windows/Fonts/msyh.ttc'`。测试会在内存排版一张中文攻略，核对识别出的三个地点。

[评测脚本](evaluate.py) 包含固定人工样本。本次本地运行共 10 条地点文本，按每条文本的去重地点集合计算，合计 16 个目标。仅完整名称匹配时 6 条完全命中，微平均 F1 为 0.72。增加别名和空白归一化后 10 条完全命中，F1 为 1.00。5 条偏好样本的预算与兴趣集合均匹配。5 条本地讲解全部命中预设关键词和来源。这些数字只反映内置小样本，未覆盖开放城市、真实社交平台截图噪声或人工事实评分。

运行 `python -m shixing_ai.evaluate --models` 可在同一组样本下对比 Qwen 和 DeepSeek。将上述三个变量的 SHIXING 前缀分别换成 QWEN、DEEPSEEK 设置。未配置的模型输出 skipped，调用失败的样本标注 fallback。逐条查看 engine、elapsedMs、topicHit、sourceHit 和原文，只统计 engine=model 的实际调用，并人工核查每句是否能回溯到知识条目。本次未配置远程服务，模型客户端测试用模拟响应和超时验证。
