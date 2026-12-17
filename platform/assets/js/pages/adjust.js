/* 行程变更：选择变化、展示影响、对比前后并应用。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const DAY = [
    { time: '07:45', title: '打车去大熊猫基地', note: '40 分钟' },
    { time: '08:30', title: '大熊猫繁育研究基地', note: '4 小时' },
    { time: '13:30', title: '宽窄巷子 · 甜水面', note: '1.5 小时' },
    { time: '16:00', title: '东郊记忆', note: '2 小时' },
    { time: '19:30', title: '九眼桥夜走', note: '2 小时' },
    { time: '21:30', title: '回住处', note: '20 分钟' },
  ];

  const eventGrid = U.$('#event-grid');
  const impactList = U.$('#impact-list');
  const diffBefore = U.$('#diff-before');
  const diffAfter = U.$('#diff-after');
  const dayList = U.$('#day-list');
  const applyBtn = U.$('#apply-btn');

  let current = 'rain';

  const eventOf = (id) => studio.EVENTS.find((item) => item.id === id) || studio.EVENTS[0];

  const afterItems = () => {
    const event = eventOf(current);
    return DAY.map((item) => {
      if (item.title.includes(event.swap.from)) {
        return { time: item.time, title: event.swap.to, note: '已调整', changed: true };
      }
      return { time: item.time, title: item.title, note: item.note, changed: false };
    });
  };

  const renderEvents = () => {
    eventGrid.innerHTML = studio.EVENTS.map((event) => `
      <button class="event-btn ${event.id === current ? 'is-on' : ''}" type="button" data-event="${event.id}" aria-pressed="${event.id === current}">
        <strong>${U.escapeHTML(event.label)}</strong>
        <span>${U.escapeHTML(event.desc)}</span>
      </button>`).join('');
    U.$('#event-note').textContent = `正在模拟：${eventOf(current).label}`;
  };

  const renderImpacts = () => {
    const event = eventOf(current);
    impactList.innerHTML = event.impacts.map((item) => `
      <div class="impact-row">
        <small class="impact-tag">${U.escapeHTML(item.time)}</small>
        <div>
          <strong>${U.escapeHTML(item.title)}</strong>
          <small>${U.escapeHTML(item.text)}</small>
        </div>
        <span class="impact-tag">${U.escapeHTML(item.kind)}</span>
      </div>`).join('');
    U.$('#impact-count').textContent = `${event.impacts.filter((item) => item.kind !== '保持').length} 处需要调整`;
  };

  const renderDiff = () => {
    const after = afterItems();
    diffBefore.innerHTML = DAY.map((item) => `<li>${U.escapeHTML(item.time)} ${U.escapeHTML(item.title)}</li>`).join('');
    diffAfter.innerHTML = after.map((item) => `
      <li class="${item.changed ? 'is-added' : ''}">${U.escapeHTML(item.time)} ${U.escapeHTML(item.title)}</li>`).join('');
  };

  const renderDay = () => {
    const event = eventOf(current);
    const affected = new Set(event.impacts.filter((item) => item.kind !== '保持').map((item) => item.title));
    dayList.innerHTML = DAY.map((item) => {
      const hit = [...affected].some((title) => item.title.includes(title) || title.includes(item.title));
      return `
        <li class="analysis-row ${hit ? 'is-warn' : ''}">
          <b>${U.escapeHTML(item.time)}</b>
          <div><strong>${U.escapeHTML(item.title)}</strong><p>${U.escapeHTML(item.note)}${hit ? ' · 受影响' : ''}</p></div>
        </li>`;
    }).join('');
  };

  const renderApply = () => {
    const applied = studio.state().applied.includes(current);
    applyBtn.disabled = applied;
    applyBtn.innerHTML = applied
      ? '<svg class="icon" aria-hidden="true"><use href="#icon-check"></use></svg> 已应用'
      : '<svg class="icon" aria-hidden="true"><use href="#icon-check"></use></svg> 应用调整';
    U.$('#apply-note').textContent = applied
      ? '这套调整已经写进路线，可以在路线页看到。'
      : '应用后，路线会更新到「我的路线」。';
  };

  const render = () => {
    renderEvents();
    renderImpacts();
    renderDiff();
    renderDay();
    renderApply();
  };

  eventGrid.addEventListener('click', (event) => {
    const button = event.target.closest('[data-event]');
    if (!button) return;
    current = button.dataset.event;
    render();
  });

  applyBtn.addEventListener('click', () => {
    const state = studio.state();
    const applied = state.applied.includes(current) ? state.applied : state.applied.concat(current);
    studio.patch({ applied });
    renderApply();
    U.showToast(`已按「${eventOf(current).label}」调整路线，只改动了受影响的安排。`);
  });

  render();
})();
