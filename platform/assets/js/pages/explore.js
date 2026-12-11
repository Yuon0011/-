/* 周边探索：兴趣筛选、关键词搜索与收藏。 */
(() => {
  'use strict';

  const RC = window.RC;
  const U = RC.utils;
  const D = RC.data;

  let activeCategory = 'all';
  const favorites = new Set(U.storage.get(D.STORAGE_KEYS.favorites, []));

  const applyFilters = ({ city = null } = {}) => {
    const query = (document.getElementById('explore-query')?.value || '').trim().toLowerCase();
    let visible = 0;

    document.querySelectorAll('#places-grid .place-card').forEach((card) => {
      const categories = (card.dataset.category || '').split(/\s+/);
      const matchesCategory = activeCategory === 'all' || categories.includes(activeCategory);
      const text = `${card.dataset.name || ''} ${card.textContent || ''}`.toLowerCase();
      const matchesQuery = !query || text.includes(query);
      const matches = matchesCategory && matchesQuery;
      card.classList.toggle('is-filtered-out', !matches);
      if (matches) visible += 1;
    });

    const count = document.getElementById('place-count');
    if (count) count.textContent = `${visible} 个地点`;
    const empty = document.getElementById('places-empty');
    if (empty) empty.hidden = visible > 0;

    if (city && city !== '成都') {
      U.showToast('当前原型内置成都周边地点，更多城市将在数据接入后开放。');
    }
    if (query && visible === 0) {
      U.showToast('没有找到匹配的地点，换个关键词试试。');
    }
  };

  const applyFavoriteState = () => {
    document.querySelectorAll('.save-btn').forEach((button) => {
      const place = button.closest('.place-card')?.dataset.name || '';
      const saved = favorites.has(place);
      button.classList.toggle('is-saved', saved);
      button.setAttribute('aria-pressed', String(saved));
      button.setAttribute('aria-label', `${saved ? '取消收藏' : '收藏'}${place.split(' ')[0]}`);
    });
  };

  document.querySelectorAll('[data-place-filter]').forEach((button) => {
    button.addEventListener('click', () => {
      activeCategory = button.dataset.placeFilter;
      document.querySelectorAll('[data-place-filter]').forEach((tab) => {
        const active = tab.dataset.placeFilter === activeCategory;
        tab.classList.toggle('is-active', active);
        tab.setAttribute('aria-selected', String(active));
      });
      applyFilters();
    });
  });

  const runSearch = () => applyFilters({ city: document.getElementById('explore-city')?.value.trim() });
  document.getElementById('explore-search-btn')?.addEventListener('click', runSearch);
  document.getElementById('explore-query')?.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      runSearch();
    }
  });
  document.getElementById('explore-city')?.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      runSearch();
    }
  });

  document.addEventListener('click', (event) => {
    const button = event.target.closest('.save-btn');
    if (!button) return;
    const place = button.closest('.place-card')?.dataset.name;
    if (!place) return;
    if (favorites.has(place)) {
      favorites.delete(place);
      U.showToast('已取消收藏。');
    } else {
      favorites.add(place);
      U.showToast(`已收藏「${place.split(' ')[0]}」，回头放进你的路线。`);
    }
    U.storage.set(D.STORAGE_KEYS.favorites, Array.from(favorites));
    applyFavoriteState();
  });

  applyFavoriteState();
  applyFilters();

  // 从首页「当地味道」跳转过来时，给固定导航留出偏移。
  if (window.location.hash === '#food') {
    const food = document.getElementById('food');
    if (food) {
      window.setTimeout(() => {
        const top = food.getBoundingClientRect().top + window.scrollY - 104;
        window.scrollTo({ top, behavior: 'smooth' });
      }, 120);
    }
  }
})();
