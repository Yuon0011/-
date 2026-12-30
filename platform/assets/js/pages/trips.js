/* 我的路线：本地草稿卡片、状态筛选、统计与邀请提示。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const D = SX.data;

  SX.tripStore.renderCards('#all-trip-grid');
  if (sessionStorage.getItem('planning.singleDay.v1')) {
    const link = document.createElement('a');
    link.href = 'plan.html?source=algorithm';
    link.className = 'btn btn-primary';
    link.textContent = '查看本标签页最近生成的单日路线';
    U.$('.trips-head').after(link);
  }

  const updateStats = () => {
    const stats = document.querySelector('.trip-stats');
    if (!stats) return;
    const strongs = Array.from(stats.querySelectorAll('.stat-item strong'));
    const custom = SX.tripStore.list();
    if (strongs[0]) strongs[0].textContent = String(3 + custom.length);
    if (strongs[1]) {
      const extraDays = custom.reduce((total, plan) => total + plan.daysCount, 0);
      strongs[1].textContent = String(11 + extraDays);
    }
  };

  const updateFilterCounts = () => {
    const cards = Array.from(document.querySelectorAll('#all-trip-grid .trip-card'));
    const counts = {
      all: cards.length,
      soon: cards.filter((card) => card.dataset.tripStatus === 'soon').length,
      planning: cards.filter((card) => card.dataset.tripStatus === 'planning').length,
      draft: cards.filter((card) => card.dataset.tripStatus === 'draft').length,
    };
    document.querySelectorAll('[data-trip-filter]').forEach((button) => {
      const countNode = button.querySelector('span');
      if (countNode) countNode.textContent = String(counts[button.dataset.tripFilter] ?? 0);
    });
  };

  const applyFilter = (filter) => {
    document.querySelectorAll('[data-trip-filter]').forEach((button) => {
      const active = button.dataset.tripFilter === filter;
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-selected', String(active));
    });

    let visible = 0;
    document.querySelectorAll('#all-trip-grid .trip-card').forEach((card) => {
      const matches = filter === 'all' || card.dataset.tripStatus === filter;
      card.hidden = !matches;
      if (matches) visible += 1;
    });
    const empty = document.getElementById('trip-filter-empty');
    if (empty) empty.hidden = visible > 0;
  };

  document.querySelectorAll('[data-trip-filter]').forEach((button) => {
    button.addEventListener('click', () => applyFilter(button.dataset.tripFilter));
  });

  const dismissButton = document.querySelector('[data-action="dismiss-invite"]');
  dismissButton?.addEventListener('click', () => {
    const banner = document.getElementById('trip-invite-banner');
    if (banner) {
      banner.style.transition = 'opacity .25s, transform .25s';
      banner.style.opacity = '0';
      banner.style.transform = 'translateY(6px)';
      window.setTimeout(() => banner.remove(), 260);
    }
    U.storage.set(D.STORAGE_KEYS.inviteDismissed, true);
    U.showToast('好，邀请先放在这里，随时可以再回来看看。');
  });

  if (U.storage.get(D.STORAGE_KEYS.inviteDismissed, false)) {
    document.getElementById('trip-invite-banner')?.remove();
  }

  updateStats();
  updateFilterCounts();
  applyFilter('all');
})();
