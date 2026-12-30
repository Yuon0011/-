/* A+C+D 联调：把已确认的 D 结果交给现有 C 请求，并在结果页请求讲解。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;
  const ai = SX.ai;

  const mountNarration = () => {
    const computed = U.$('#computed');
    if (!computed?.querySelector('.computed-stop') || !ai) return;
    const panel = document.createElement('section');
    panel.className = 'panel ai-narration-panel';
    panel.innerHTML = `<div class="panel-head"><h2>整条路线讲解</h2></div>
      <p class="panel-note">使用本地知识库生成；未配置模型密钥时仍可运行。</p>
      <button class="btn btn-soft btn-sm" type="button" id="ai-narrate">生成讲解</button>
      <p role="alert" class="panel-note"></p><div id="ai-narration-text"></div>`;
    computed.append(panel);
    panel.querySelector('#ai-narrate').addEventListener('click', async () => {
      const status = panel.querySelector('[role=alert]');
      const output = panel.querySelector('#ai-narration-text');
      const stored = sessionStorage.getItem('planning.singleDay.v1');
      if (!stored) {
        status.textContent = '没有可用的路线结果，请返回团队页重新生成。';
        return;
      }
      try {
        const plan = JSON.parse(stored);
        const response = await ai.request('narration', {
          planId: 'ai-integrated-plan',
          dayId: 'day-1',
          city: '成都',
          tone: '轻松、具体、不要导游腔',
          context: {
            activities: plan.route.order,
            food: plan.recommendations.restaurants.map(id => studio.place(id)?.name || id),
            mode: 'standard',
          },
        });
        output.textContent = response.data.text || '当前路线没有可用讲解。';
        status.textContent = `来源：${response.meta.engine === 'local' ? '本地知识库' : response.meta.engine}`;
      } catch (error) {
        status.textContent = error.message || '讲解生成失败，请稍后重试';
      }
    });
  };

  if (document.body?.dataset.page === 'plan') mountNarration();
})();
