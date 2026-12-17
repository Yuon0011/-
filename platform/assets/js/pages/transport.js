/* 交通查询页：交通方式切换、示例班次与价格排序。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const D = SX.data;
  const $ = U.$;

  const state = {
    mode: 'train',
    results: null,
    query: null,
    priceSort: false,
    added: new Set(),
  };

  const updateCityCodes = () => {
    const from = $('#from-city');
    const to = $('#to-city');
    if (from) $('#from-code').textContent = D.cityCode(from.value.trim());
    if (to) $('#to-code').textContent = D.cityCode(to.value.trim());
  };

  const setMode = (mode) => {
    state.mode = mode;
    document.querySelectorAll('[data-transport-mode]').forEach((tab) => {
      const active = tab.dataset.transportMode === mode;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', String(active));
    });
    const label = $('#search-submit-label');
    if (label) label.textContent = mode === 'train' ? '查火车票' : '查机票';
    const emptyTitle = $('.empty-copy h2');
    if (emptyTitle) emptyTitle.textContent = mode === 'train' ? '路线正在等你选定' : '下一班飞机，飞去哪里？';
    $('#transport-results').hidden = true;
    $('#transport-empty').hidden = false;
    state.results = null;
    state.priceSort = false;
    state.added.clear();
  };

  const routeSeed = (from, to) =>
    Array.from(`${from}${to}`).reduce((sum, character) => sum + character.charCodeAt(0), 0);

  const buildOptions = ({ mode, from, to, passengers }) => {
    const seed = routeSeed(from, to);
    const priceOffset = seed % 70;

    if (mode === 'train') {
      const base = 486 + priceOffset;
      return [
        { id: 't1', code: 'G8502', operator: '复兴号', start: '08:30', end: '11:18', duration: '2小时48分', price: base + 152, tags: ['二等座有票', '充电插座'], good: '推荐' },
        { id: 't2', code: 'G2845', operator: '和谐号', start: '10:12', end: '13:25', duration: '3小时13分', price: base + 126, tags: ['静音车厢', '有餐车'] },
        { id: 't3', code: 'D8756', operator: '动车', start: '14:05', end: '18:02', duration: '3小时57分', price: base, tags: ['二等座有票', '可候补'] },
      ].map((option) => ({
        ...option,
        fromLabel: `${from}站`,
        toLabel: `${to}站`,
        kind: 'train',
        passengers,
      }));
    }

    const base = 620 + priceOffset;
    return [
      { id: 'f1', code: '3U8641', operator: '四川航空', start: '07:40', end: '09:05', duration: '1小时25分', price: base + 140, tags: ['直飞', '含 20kg 行李'], good: '推荐' },
      { id: 'f2', code: 'CA4412', operator: '中国国航', start: '12:20', end: '13:45', duration: '1小时25分', price: base + 220, tags: ['直飞', '可退改'] },
      { id: 'f3', code: 'MU5856', operator: '东方航空', start: '18:10', end: '19:35', duration: '1小时25分', price: base + 70, tags: ['直飞', '经济舱'] },
    ].map((option) => ({
      ...option,
      fromLabel: `${from} ${D.cityCode(from)}`,
      toLabel: `${to} ${D.cityCode(to)}`,
      kind: 'flight',
      passengers,
    }));
  };

  const renderResults = () => {
    const list = $('#result-list');
    if (!list || !state.results || !state.query) return;
    let options = [...state.results];
    if ($('#morning-only')?.checked) {
      options = options.filter((option) => Number(option.start.split(':')[0]) < 12);
    }
    if (state.priceSort) options.sort((a, b) => a.price - b.price);

    if (!options.length) {
      list.innerHTML = `
        <div class="inline-empty">
          <strong>这个时间段暂时没有合适的班次</strong>
          <p>取消「上午出发」再查一次，或者换一个日期看看。</p>
        </div>`;
      return;
    }

    list.innerHTML = options.map((option) => {
      const added = state.added.has(option.id);
      return `
      <article class="result-card ${added ? 'is-added' : ''}" data-kind="${U.escapeHTML(option.kind)}" data-result-id="${U.escapeHTML(option.id)}">
        <div class="operator">
          <span class="operator-badge">${option.kind === 'train' ? 'RAIL' : 'FLY'}</span>
          <span class="operator-info">
            <strong>${U.escapeHTML(option.code)}</strong>
            <small>${U.escapeHTML(option.operator)}</small>
          </span>
        </div>
        <div class="result-route">
          <div class="time-block">
            <strong>${U.escapeHTML(option.start)}</strong>
            <span>${U.escapeHTML(option.fromLabel)}</span>
          </div>
          <div class="duration-track">
            <small>${U.escapeHTML(option.duration)} · 直达</small>
            <span class="duration-line"><i></i></span>
          </div>
          <div class="time-block end">
            <strong>${U.escapeHTML(option.end)}</strong>
            <span>${U.escapeHTML(option.toLabel)}</span>
          </div>
        </div>
        <div class="result-tags">
          ${option.good ? `<span class="tag-good">${U.escapeHTML(option.good)}</span>` : ''}
          ${option.tags.map((tag) => `<span>${U.escapeHTML(tag)}</span>`).join('')}
        </div>
        <div class="result-price">
          <div class="price-main"><span>¥</span><strong>${option.price}</strong><small>/人</small></div>
          <button class="add-candidate" type="button" data-add-result="${U.escapeHTML(option.id)}">${added ? '已加入' : '加入候选'}</button>
        </div>
      </article>`;
    }).join('');

    $('#results-title').textContent = `${state.query.from} → ${state.query.to}`;
    $('#results-subtitle').textContent =
      `${U.cnDate(state.query.date)} · ${state.query.passengers} 位乘客 · ${state.mode === 'train' ? '火车' : '航班'}`;
  };

  const submit = () => {
    const from = $('#from-city').value.trim();
    const to = $('#to-city').value.trim();
    const date = $('#depart-date').value;
    const passengers = $('#passengers').value;

    if (!from || !to) {
      U.showToast('先写下出发地和目的地，再帮你看看怎么去。');
      return;
    }
    if (from === to) {
      U.showToast('出发地和目的地是同一个地方，换一个城市试试。');
      return;
    }
    if (!date) {
      U.showToast('选一个出发日期吧。');
      return;
    }

    state.query = { from, to, date, passengers };
    state.results = buildOptions({ mode: state.mode, from, to, passengers });
    state.priceSort = false;
    state.added.clear();
    const sortButton = $('#filter-results');
    if (sortButton) sortButton.innerHTML = `${U.icon('icon-filter')}价格排序`;

    $('#transport-empty').hidden = true;
    $('#transport-results').hidden = false;
    renderResults();
    const content = $('#transport-results');
    const top = content.getBoundingClientRect().top + window.scrollY - 90;
    window.scrollTo({ top, behavior: 'smooth' });
  };

  const setRoute = (from, to, autoSubmit = false) => {
    $('#from-city').value = from;
    $('#to-city').value = to;
    updateCityCodes();
    if (autoSubmit) submit();
  };

  const dateInput = $('#depart-date');
  if (dateInput) {
    dateInput.value = U.toISO(U.addDays(U.startOfToday(), 7));
    dateInput.min = U.toISO(U.startOfToday());
  }
  updateCityCodes();

  document.querySelectorAll('[data-transport-mode]').forEach((tab) => {
    tab.addEventListener('click', () => setMode(tab.dataset.transportMode));
  });

  $('#from-city')?.addEventListener('input', updateCityCodes);
  $('#to-city')?.addEventListener('input', updateCityCodes);

  $('#swap-cities')?.addEventListener('click', () => {
    const from = $('#from-city');
    const to = $('#to-city');
    const temp = from.value;
    from.value = to.value;
    to.value = temp;
    updateCityCodes();
  });

  $('#transport-form')?.addEventListener('submit', (event) => {
    event.preventDefault();
    submit();
  });

  document.querySelectorAll('[data-route], [data-suggest-route]').forEach((button) => {
    button.addEventListener('click', () => {
      const value = button.dataset.route || button.dataset.suggestRoute;
      if (!value) return;
      const [from, to] = value.split('|');
      setRoute(from, to, true);
    });
  });

  $('#filter-results')?.addEventListener('click', () => {
    if (!state.results) {
      U.showToast('先查询一条路线，再按价格排序。');
      return;
    }
    state.priceSort = !state.priceSort;
    const button = $('#filter-results');
    button.innerHTML = state.priceSort
      ? `${U.icon('icon-wallet')}推荐排序`
      : `${U.icon('icon-filter')}价格排序`;
    renderResults();
    U.showToast(state.priceSort ? '已经按人均价格从低到高排序。' : '已恢复推荐排序。');
  });

  $('#morning-only')?.addEventListener('change', () => {
    if (state.results) renderResults();
  });

  document.addEventListener('click', (event) => {
    const addButton = event.target.closest('[data-add-result]');
    if (!addButton) return;
    const option = state.results?.find((item) => item.id === addButton.dataset.addResult);
    if (!option) return;
    const card = addButton.closest('.result-card');
    if (state.added.has(option.id)) {
      state.added.delete(option.id);
      card.classList.remove('is-added');
      addButton.textContent = '加入候选';
      return;
    }
    state.added.add(option.id);
    card.classList.add('is-added');
    addButton.textContent = '已加入';
    U.showToast(`已把 ${option.code} 加入候选，稍后可以排进路线。`);
  });
})();
