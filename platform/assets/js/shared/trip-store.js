/* 路线数据仓库：读取示例路线、创建/保存自定义草稿、生成路线卡片。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const D = SX.data;
  let customPlans = U.storage.get(D.STORAGE_KEYS.customPlans, []);
  if (!Array.isArray(customPlans)) customPlans = [];

  let planOverrides = U.storage.get(D.STORAGE_KEYS.planOverrides, {});
  if (!planOverrides || typeof planOverrides !== 'object') planOverrides = {};

  // 示例路线也允许编辑；把改动以覆盖层写入本地，跨页面后仍能保留。
  Object.entries(planOverrides).forEach(([id, snapshot]) => {
    if (D.samplePlans[id] && snapshot && typeof snapshot === 'object') {
      Object.assign(D.samplePlans[id], snapshot);
    }
  });

  const saveAll = () => U.storage.set(D.STORAGE_KEYS.customPlans, customPlans);

  const buildCustomPlan = ({ destination, startDate, daysCount, company, style }) => {
    const id = `trip-${Date.now().toString(36)}`;
    const start = U.parseISO(startDate) || U.addDays(U.startOfToday(), 7);
    const safeDays = Math.min(14, Math.max(1, Number(daysCount) || 1));
    const days = Array.from({ length: safeDays }, (_, index) => {
      const date = U.addDays(start, index);
      return {
        id: `${id}-d${index + 1}`,
        tabDate: U.shortDate(date),
        dateLabel: U.cnDate(date),
        weekday: U.cnWeekday(date),
        title: index === 0 ? '抵达与安顿' : index === 1 ? '去最想去的地方' : '自由探索 · 慢慢来',
        items: [],
      };
    });

    const members = [{ ...D.CURRENT_USER, role: '创建者', online: true }];
    if (company === 'together') {
      members.push({ name: '待加入的同伴', initial: '＋', color: 'ghost', role: '邀请中', online: false });
    }

    return {
      id,
      custom: true,
      createdAt: Date.now(),
      title: `${destination}，绕一圈`,
      destination,
      region: '目的地待补充',
      status: 'custom',
      style,
      startDate: U.toISO(start),
      endDate: U.toISO(U.addDays(start, safeDays - 1)),
      daysCount: safeDays,
      nights: Math.max(0, safeDays - 1),
      members,
      budget: { transport: 0, stay: 0, food: 0, ticket: 0, people: company === 'together' ? 2 : 1 },
      checklist: [
        { label: '带好身份证', done: false },
        { label: '充电宝充满电', done: false },
        { label: '提前预约想去的景点', done: false },
        { label: '下载离线地图', done: false },
      ],
      tip: '这是你的新路线草稿。先把最想去的两三个地方放进来，其余的留到路上再决定。',
      days,
    };
  };

  const getPlan = (id) => D.samplePlans[id] || customPlans.find((plan) => plan.id === id) || null;

  const createPlan = (input) => {
    const plan = buildCustomPlan(input);
    customPlans.push(plan);
    saveAll();
    return plan;
  };

  const persist = (plan) => {
    if (!plan) return;
    if (plan.custom) {
      const index = customPlans.findIndex((item) => item.id === plan.id);
      if (index >= 0) customPlans[index] = plan;
      else customPlans.push(plan);
      saveAll();
      return;
    }

    planOverrides[plan.id] = JSON.parse(JSON.stringify({
      title: plan.title,
      startDate: plan.startDate,
      endDate: plan.endDate,
      daysCount: plan.daysCount,
      nights: plan.nights,
      budget: plan.budget,
      checklist: plan.checklist,
      days: plan.days,
      tip: plan.tip,
    }));
    U.storage.set(D.STORAGE_KEYS.planOverrides, planOverrides);
  };

  const createdTime = (plan) => {
    if (plan.createdAt) return Number(plan.createdAt);
    const stamp = Number.parseInt(String(plan.id || '').split('-')[1], 36);
    return Number.isFinite(stamp) ? stamp : 0;
  };

  const sortedCustomPlans = () => [...customPlans].sort((a, b) => createdTime(b) - createdTime(a));

  const tripCardTemplate = (plan) => {
    const status = D.STATUS_META[plan.status === 'custom' ? 'custom' : plan.status] || D.STATUS_META.draft;
    const dateLine = plan.startDate
      ? `${U.cnDate(plan.startDate)} – ${U.cnDate(plan.endDate)}`
      : '日期待定';
    const members = plan.members.slice(0, 3)
      .map((member) => `<span class="avatar avatar-${U.escapeHTML(member.color)}">${U.escapeHTML(member.initial)}</span>`)
      .join('');

    return `
      <a class="trip-card" href="plan.html?id=${encodeURIComponent(plan.id)}" data-custom-trip="${U.escapeHTML(plan.id)}" data-trip-status="draft">
        <div class="trip-cover">
          <img src="assets/img/${U.escapeHTML(D.imageForCity(plan.destination))}" alt="${U.escapeHTML(plan.destination)}路线封面插画">
          <span class="status-pill ${status.className}">${status.label}</span>
          <span class="cover-day">${String(plan.daysCount).padStart(2, '0')} DAYS</span>
        </div>
        <div class="trip-body">
          <div class="trip-title-row">
            <h3>${U.escapeHTML(plan.title)}</h3>
            <svg class="icon trip-arrow" aria-hidden="true"><use href="#icon-arrow-up-right"></use></svg>
          </div>
          <p class="trip-meta"><svg class="icon" aria-hidden="true"><use href="#icon-calendar"></use></svg> ${U.escapeHTML(dateLine)} · ${plan.members.length}人同行</p>
          <div class="trip-foot">
            <span class="trip-progress"><i style="width:8%"></i></span>
            <span class="trip-progress-label">刚刚创建</span>
            <div class="avatar-stack avatar-stack-xs">${members}</div>
          </div>
        </div>
      </a>`;
  };

  const renderCards = (gridOrSelector, limit = 0) => {
    const grid = typeof gridOrSelector === 'string' ? document.querySelector(gridOrSelector) : gridOrSelector;
    if (!grid) return 0;
    grid.querySelectorAll('.trip-card[data-custom-trip]').forEach((card) => card.remove());
    const newCard = grid.querySelector('.new-trip-card');
    const plans = limit ? sortedCustomPlans().slice(0, limit) : sortedCustomPlans();
    plans.forEach((plan) => {
      const wrapper = document.createElement('div');
      wrapper.innerHTML = tripCardTemplate(plan).trim();
      const card = wrapper.firstElementChild;
      if (card) grid.insertBefore(card, newCard);
    });
    return plans.length;
  };

  SX.tripStore = {
    getPlan,
    createPlan,
    persist,
    renderCards,
    list: sortedCustomPlans,
    count: () => customPlans.length,
  };
})();
