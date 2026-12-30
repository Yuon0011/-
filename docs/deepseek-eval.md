# DeepSeek 本地对照评测

Windows 可使用 .\deepseek-local.ps1 启动默认 DeepSeek 导览。首次输入后通过 Windows DPAPI 加密保存在当前用户的 LocalAppData\ShixingAI\deepseek.dpapi，后续启动自动读取。参数 -Replace 更换，-Evaluate 运行对照实验。进程环境变量 DEEPSEEK_API_KEY 优先。打开导览即可能产生费用。删除该文件可以清除本机缓存。

Python 3.10 以上。Windows 双击根目录 run-deepseek.cmd，其他系统运行 python -m shixing_ai.deepseek_report。输入 Y 确认后，程序按顺序向官方接口发送五个成都样例的检索资料和讲解要求，可能产生费用。使用 DEEPSEEK_API_KEY 或在终端隐藏输入，不要把密钥写入文件。若只想运行本地测试，选择 N 或运行 python -m shixing_ai.deepseek_report --offline。

官方接口 https://api.deepseek.com/chat/completions，评测模型 deepseek-flash。设置 DEEPSEEK_INPUT_PER_MILLION 和 DEEPSEEK_OUTPUT_PER_MILLION 可按统一币种估算费用，未区分缓存折扣，不代替账单。一键评测不会改动已启动的导览服务。

HTML 和 JSON 输出至用户主目录 ShixingReports。每次以独立时间戳保存，可在浏览器中打印为 PDF。仅 engine=model 计入有效模型样本。校验失败可能仍计费。主题命中为关键词检查，来源命中为内部条目标识匹配，均不能证明事实正确。请人工复核逐条文本。未返回用量时不推断费用。

五个样例为武侯祠摄影、人民公园美食、四川博物院历史、东郊记忆摄影和建设巷美食。真实服务未配置时选择本地模式。模拟测试见 tests/test_deepseek_report.py。
