/* 地点库：兴趣筛选、关键词搜索、收藏，以及“必去 / 可选 / 不感兴趣”标记。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const D = SX.data;

  const MARKS_KEY = 'shixing_place_marks_v1';
  const MARK_LABEL = { '': '标记为必去', must: '必去', maybe: '可选', no: '不感兴趣' };
  const MARK_NEXT = { '': 'must', must: 'maybe', maybe: 'no', no: '' };

  let activeCategory = 'all';
  let mustOnly = false;
  const favorites = new Set(U.storage.get(D.STORAGE_KEYS.favorites, []));
  let marks = U.storage.get(MARKS_KEY, {});
  if (!marks || typeof marks !== 'object') marks = {};

  const cards = () => Array.from(document.querySelectorAll('#places-grid .place-card'));

  const markOf = (card) => markOfName(card.dataset.name);

  function markOfName(name) {
    return Object.prototype.hasOwnProperty.call(marks, name) ? marks[name] : '';
  }

  const injectMarkButtons = () => {
    cards().forEach((card) => {
      if (card.querySelector('[data-mark]')) return;
      const body = card.querySelector('.place-body');
      if (!body) return;
      const row = document.createElement('div');
      row.className = 'mark-row';
      row.innerHTML = '<button class="mark-btn" type="button" data-mark aria-pressed="false"><svg class="icon" aria-hidden="true"><use href="#icon-vote"></use></svg><span data-mark-label>标记为必去</span></button>';
      body.appendChild(row);
    });
    paintMarks();
  };

  const paintMarks = () => {
    cards().forEach((card) => {
      const button = card.querySelector('[data-mark]');
      if (!button) return;
      const value = markOf(card);
      button.dataset.mark = value;
      button.className = `mark-btn ${value ? `is-${value}` : ''}`;
      button.setAttribute('aria-pressed', String(Boolean(value)));
      const label = button.querySelector('[data-mark-label]');
      if (label) label.textContent = MARK_LABEL[value] || MARK_LABEL[''];
    });
    const mustCount = cards().filter((card) => markOf(card) === 'must').length;
    const counter = document.getElementById('must-count');
    if (counter) counter.textContent = String(mustCount);
  };

  const applyFilters = ({ city = null } = {}) => {
    const query = (document.getElementById('explore-query')?.value || '').trim().toLowerCase();
    let visible = 0;

    cards().forEach((card) => {
      const categories = (card.dataset.category || '').split(/\s+/);
      const matchesCategory = activeCategory === 'all' || categories.includes(activeCategory);
      const text = `${card.dataset.name || ''} ${card.textContent || ''}`.toLowerCase();
      const matchesQuery = !query || text.includes(query);
      const matchesMark = !mustOnly || markOf(card) === 'must';
      const matches = matchesCategory && matchesQuery && matchesMark;
      card.classList.toggle('is-filtered-out', !matches);
      if (matches) visible += 1;
    });

    const count = document.getElementById('place-count');
    if (count) count.textContent = `${visible} 个地点`;
    const empty = document.getElementById('places-empty');
    if (empty) empty.hidden = visible > 0;

    if (city && city !== '成都') {
      U.showToast('目前内置成都的地点，其他城市还在接入。');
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

  document.getElementById('must-filter')?.addEventListener('click', (event) => {
    mustOnly = !mustOnly;
    event.currentTarget.classList.toggle('is-active', mustOnly);
    event.currentTarget.setAttribute('aria-pressed', String(mustOnly));
    applyFilters();
  });

  document.addEventListener('click', (event) => {
    const save = event.target.closest('.save-btn');
    if (save) {
      const place = save.closest('.place-card')?.dataset.name;
      if (!place) return;
      if (favorites.has(place)) {
        favorites.delete(place);
        U.showToast('已取消收藏。');
      } else {
        favorites.add(place);
        U.showToast(`已收藏「${place.split(' ')[0]}」，可以放进路线了。`);
      }
      U.storage.set(D.STORAGE_KEYS.favorites, Array.from(favorites));
      applyFavoriteState();
      return;
    }

    const markButton = event.target.closest('[data-mark]');
    if (!markButton) return;
    const card = markButton.closest('.place-card');
    const name = card?.dataset.name;
    if (!name) return;
    const next = MARK_NEXT[markOfName(name)] || '';
    if (next) marks[name] = next;
    else delete marks[name];
    U.storage.set(MARKS_KEY, marks);
    paintMarks();
    applyFilters();
    U.showToast(next ? `已标记为「${MARK_LABEL[next]}」。` : '已取消标记。');
  });

  injectMarkButtons();
  applyFavoriteState();
  applyFilters();

  // 从其他页面跳转过来时，给固定导航留出偏移。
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
