/* A+C+D 联调：把已确认的 D 结果交给现有 C 请求，并在结果页请求讲解。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;
  const ai = SX.ai;

  const applyPreference = (memberId, data) => {
    const weights = data.member?.weights || {};
    const interests = Object.keys(weights).filter(key => Number(weights[key]) > 0);
    if (interests.length) studio.setPref(memberId, 'interests', interests);
    if (Number.isInteger(data.budgetCents)) studio.setPref(memberId, 'budget', data.budgetCents / 100);
    const must = (data.required || []).map(id => studio.place(id)?.name).filter(Boolean);
    if (must.length) studio.setPref(memberId, 'must', must);
    if (Array.isArray(data.avoid) && data.avoid.length) studio.setPref(memberId, 'avoid', data.avoid);
    const votes = Object.assign({}, studio.state().votes);
    for (const id of data.excluded || []) votes[id] = 'no';
    studio.patch({votes});
    window.dispatchEvent(new CustomEvent('ai-preference-applied'));
  };

  const mountPreference = () => {
    const root = U.$('#planner');
    if (!root || !ai) return;
    const panel = document.createElement('section');
    panel.className = 'panel ai-pref-import';
    panel.innerHTML = `<div class="panel-head"><h2>从攻略提取当前成员偏好</h2></div>
      <p class="panel-note">先在灵感库完成 D 组解析，再选择成员覆盖兴趣、预算和约束。识别结果仍需人工核对。</p>
      <label>成员 <select id="ai-pref-member"></select></label>
      <button class="btn btn-soft btn-sm" type="button" id="ai-pref-apply">提取并应用</button>
      <p role="alert" class="panel-note"></p>`;
    root.parentNode.insertBefore(panel, root);
    const select = panel.querySelector('#ai-pref-member');
    select.innerHTML = studio.MEMBERS.map(member => `<option value="${U.escapeHTML(member.id)}">${U.escapeHTML(member.name)}</option>`).join('');
    panel.querySelector('#ai-pref-apply').addEventListener('click', async () => {
      const status = panel.querySelector('[role=alert]');
      const text = sessionStorage.getItem('ai.guide.text') || '';
      if (!text) {
        status.textContent = '请先到灵感库解析一段文字或截图。';
        return;
      }
      const button = panel.querySelector('#ai-pref-apply');
      button.disabled = true;
      status.textContent = '提取中…';
      try {
        const result = await ai.request('preferences', {
          memberId: select.value,
          city: '成都',
          text,
        });
        applyPreference(select.value, result.data);
        status.textContent = result.data.warnings?.length
          ? `已应用，仍需核对：${result.data.warnings.join('；')}`
          : '已应用 D 组识别结果，请核对后生成路线。';
      } catch (error) {
        status.textContent = error.message || '偏好提取失败，请人工填写';
      } finally {
        button.disabled = false;
      }
    });
  };

  const mountNarration = () => {
    const computed = U.$('#computed');
    if (!computed || !ai) return;
    const panel = document.createElement('section');
    panel.className = 'panel ai-narration-panel';
    panel.innerHTML = `<div class="panel-head"><h2>D 组路线讲解</h2></div>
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
            food: plan.recommendations.restaurants,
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

  if (document.body?.dataset.page === 'team') mountPreference();
  if (document.body?.dataset.page === 'plan') mountNarration();
})();
