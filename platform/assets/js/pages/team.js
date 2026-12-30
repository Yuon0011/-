/* 协作：成员偏好编辑与群体需求分析。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const AVOID = ['爬山', '排队', '早起', '门票贵', '辣', '花生', '海鲜', '香菜'];

  const memberGrid = U.$('#member-grid');
  const editor = U.$('#pref-editor');
  const analysisList = U.$('#analysis-list');
  let selectedId = studio.room?.seat || studio.MEMBERS[0].id;

  const selectedMember = () => studio.MEMBERS.find((member) => member.id === selectedId) || studio.MEMBERS[0];

  const renderMembers = () => {
    memberGrid.innerHTML = studio.MEMBERS.map((member) => {
      const pref = studio.memberPrefs(member);
      const active = member.id === selectedId;
      return `
        <button class="member-card ${active ? 'is-active' : ''}" type="button" data-member="${member.id}" aria-pressed="${active}">
          <span class="avatar avatar-${member.color}">${U.escapeHTML(member.initial)}</span>
          <div>
            <strong>${U.escapeHTML(member.name)} <span class="member-role ${member.role === '创建者' ? 'is-owner' : ''}">${U.escapeHTML(member.role)}</span></strong>
            <small>${U.escapeHTML(pref.interests.slice(0, 2).join(' / '))} · ¥${pref.budget} · ${U.escapeHTML(pref.pace)}</small>
          </div>
          <svg class="icon" aria-hidden="true"><use href="#icon-arrow-right"></use></svg>
        </button>`;
    }).join('');
  };

  const chip = (label, key, value, on, extra = '') => `
    <button class="pref-chip ${on ? extra || 'is-on' : ''}" type="button" data-pref="${key}" data-value="${U.escapeHTML(value)}" aria-pressed="${on}">${U.escapeHTML(label)}</button>`;

  const renderEditor = () => {
    const member = selectedMember();
    const pref = studio.memberPrefs(member);
    const saved = new Set(studio.state().ideas.map(idea => idea.placeId));
    const spots = [...studio.PLACES].sort((a, b) => Number(saved.has(b.id)) - Number(saved.has(a.id)));

    editor.innerHTML = `
      <div class="pref-group">
        <span>兴趣 <em>可多选 · ${U.escapeHTML(member.name)}</em></span>
        <div class="pref-chips">
          ${studio.INTERESTS.map((item) => chip(item, 'interests', item, pref.interests.includes(item))).join('')}
        </div>
      </div>

      <div class="pref-group">
        <span>人均预算 <em>元</em></span>
        <div class="pref-budget">
          <input type="number" id="pref-budget" value="${Number(pref.budget) || 0}" min="0" step="0.01" aria-label="人均预算">
          <span class="pref-readout" id="pref-budget-readout">当前 ¥${Number(pref.budget) || 0} / 人</span>
        </div>
      </div>

      <div class="pref-group">
        <span>出行节奏</span>
        <div class="pref-chips">
          ${studio.PACES.map((item) => chip(item, 'pace', item, pref.pace === item)).join('')}
        </div>
      </div>

      <div class="pref-group">
        <span>交通偏好</span>
        <div class="pref-chips">
          ${studio.TRANSPORTS.map((item) => chip(item, 'transport', item, pref.transport === item)).join('')}
        </div>
      </div>

      <div class="pref-group">
        <span>必去地点 <em>可多选</em></span>
        <div class="pref-chips">
          ${spots.map(place => chip(saved.has(place.id) ? '收藏 · ' + place.name : place.name,
            'must', place.name, pref.must.includes(place.name))).join('')}
        </div>
      </div>

      <div class="pref-group">
        <span>排除地点 <em>保留每位成员的选择，冲突需协商</em></span>
        <div class="pref-chips">
          ${spots.map(place => chip(place.name, 'excluded', place.name, pref.excluded.includes(place.name), 'is-off')).join('')}
        </div>
      </div>
      <div class="pref-group">
        <span>不想参与 <em>可多选</em></span>
        <div class="pref-chips">
          ${AVOID.map((item) => chip(item, 'avoid', item, pref.avoid.includes(item), 'is-off')).join('')}
        </div>
      </div>`;
  };

  const renderAnalysis = () => {
    const total = studio.MEMBERS.reduce((sum, m) => sum + Math.round(studio.memberPrefs(m).budget * 100), 0);
    U.$('#group-budget').textContent = '¥' + (total / 100).toFixed(2);
    const rows = studio.analysis().filter(row => row.type !== 'budget');
    analysisList.innerHTML = rows.map((row, index) => `
      <li class="analysis-row ${row.warn ? 'is-warn' : ''}">
        <b>${String(index + 1).padStart(2, '0')}</b>
        <div>
          <strong>${U.escapeHTML(row.title)}</strong>
          <p>${U.escapeHTML(row.text)}</p>
        </div>
      </li>`).join('');
  };

  const rerender = () => {
    renderMembers();
    renderEditor();
    renderAnalysis();
  };

  memberGrid.addEventListener('click', (event) => {
    const card = event.target.closest('[data-member]');
    if (!card) return;
    clearPreview();
    if (studio.room && card.dataset.member !== studio.room.seat) return U.showToast('在线房间只能编辑自己的偏好');
    selectedId = card.dataset.member;
    description.value = sessionStorage.getItem('pref.original.' + selectedId) || '';
    rerender();
  });

  editor.addEventListener('click', (event) => {
    const button = event.target.closest('[data-pref]');
    if (!button) return;
    const member = selectedMember();
    const pref = studio.memberPrefs(member);
    clearPreview();
    const key = button.dataset.pref;
    const value = button.dataset.value;

    if (key === 'interests' || key === 'must' || key === 'excluded' || key === 'avoid') {
      const list = pref[key].slice();
      const index = list.indexOf(value);
      if (index >= 0) list.splice(index, 1);
      else list.push(value);
      studio.setPref(member.id, key, list);
    } else {
      studio.setPref(member.id, key, value);
    }
    rerender();
  });

  editor.addEventListener('change', (event) => {
    if (event.target.id !== 'pref-budget') return;
    const member = selectedMember();
    clearPreview();
    const value = Math.max(0, Number(event.target.value) || 0);
    studio.setPref(member.id, 'budget', value);
    U.$('#pref-budget-readout').textContent = `当前 ¥${value} / 人`;
    renderMembers();
    renderAnalysis();
    U.showToast(`${member.name} 的预算已更新为 ¥${value}。`);
  });

  U.$('#reanalyze')?.addEventListener('click', () => {
    renderAnalysis();
    U.showToast('已按最新的 4 份偏好重新分析。');
  });

  const prefForm = U.$('#ai-pref');
  prefForm.hidden = location.protocol === 'file:';
  const description = U.$('#ai-description');
  const preview = prefForm.querySelector('[role=status]');
  const confirm = U.$('#ai-confirm');
  let revision = 0;
  let pending = null;

  function clearPreview() {
    revision++;
    pending = null;
    confirm.hidden = true;
    preview.textContent = '';
  }

  description.value = sessionStorage.getItem('pref.original.' + selectedId) || '';
  description.addEventListener('input', () => {
    clearPreview();
    sessionStorage.setItem('pref.original.' + selectedId, description.value);
  });
  prefForm.addEventListener('submit', async event => {
    event.preventDefault();
    clearPreview();
    const current = revision;
    preview.textContent = '正在识别…';
    try {
      const {data} = await SX.ai.request('preferences', {
        memberId: selectedId, city: '成都', text: description.value,
      });
      if (current !== revision) return;
      const changes = {};
      const interests = studio.INTERESTS.filter(key => data.member.weights[key]);
      if (interests.length) changes.interests = interests;
      if (data.budgetCents !== null) changes.budget = data.budgetCents / 100;
      if (data.transport) changes.transport = data.transport;
      if (data.pace) changes.pace = data.pace;
      const names = ids => ids.map(id => studio.PLACES.find(p => p.id === id)?.name).filter(Boolean);
      if (data.required.length) changes.must = names(data.required);
      if (data.excluded.length) changes.excluded = names(data.excluded);
      const avoid = data.avoid.filter(label => AVOID.includes(label));
      if (avoid.length) changes.avoid = avoid;
      const labels = {interests: '兴趣', budget: '预算（元）', must: '必去', excluded: '排除', avoid: '避开', pace: '节奏', transport: '交通'};
      const lines = Object.entries(changes).map(([k, v]) => labels[k] + ' ' + v);
      if (data.avoid.length > avoid.length) lines.push('请与同伴单独确认忌口 ' + data.avoid.join('、'));
      preview.textContent = selectedMember().name + ' · ' + [...lines, ...data.warnings].join(' · ');
      if (Object.keys(changes).length && !data.required.some(id => data.excluded.includes(id))) {
        pending = changes;
        confirm.hidden = false;
        confirm.textContent = '确认替换识别到的字段';
      }
    } catch (error) {
      if (current === revision) preview.textContent = error.message;
    }
  });

  confirm.addEventListener('click', () => {
    if (!pending) return;
    for (const [key, value] of Object.entries(pending)) studio.setPref(selectedId, key, value);
    clearPreview();
    rerender();
    U.showToast('偏好已应用，请核对后生成路线。');
  });

  const copy = async (value, label) => {
    const ok = await U.copyText(value);
    U.showToast(ok ? `${label}已复制。` : '复制失败，请手动选择文本。');
  };

  U.$('#copy-code')?.addEventListener('click', () => copy('SHIX-4821', '邀请码'));
  U.$('#copy-link')?.addEventListener('click', () => copy(U.$('#invite-link').value, '邀请链接'));

  rerender();
})();
