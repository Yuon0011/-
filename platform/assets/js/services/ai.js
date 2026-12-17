/* 同源 JSON 接口。模型密钥只在 Python 服务端读取。 */
(() => {
  async function request(action, payload) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 45000);
    try {
      const response = await fetch('/api/v1/ai/' + action, {
        method: 'POST', signal: controller.signal,
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload),
      });
      const body = await response.json();
      if (!response.ok || !body.success) throw Error(body.error?.message || 'AI 服务返回异常');
      return body;
    } catch (error) {
      if (controller.signal.aborted) throw Error('请求超时，请稍后重试');
      if (error instanceof TypeError || error instanceof SyntaxError) {
        throw Error('无法连接 AI 服务，请从项目 Python 服务打开页面');
      }
      throw error;
    } finally {
      clearTimeout(timeout);
    }
  }

  function readImage(file) {
    if (!file) throw Error('请先选择截图');
    if (file.size > 5 * 1024 * 1024) throw Error('请将截图裁剪到 5 MiB 以内');
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = () => reject(Error('读取截图失败'));
      reader.readAsDataURL(file);
    });
  }

  window.SX.ai = {request, readImage};
})();
