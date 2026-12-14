/* 导览：按兴趣与讲解长度生成文本，带语音播报进度和现场提问。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const PLACES = {
    wuhou: { img: 'assets/img/spot-temple.svg', alt: '武侯祠红墙与竹影的插画' },
    renmin: { img: 'assets/img/spot-tea.svg', alt: '人民公园茶社的插画' },
    panda: { img: 'assets/img/spot-panda.svg', alt: '竹林里的大熊猫插画' },
    dongjiao: { img: 'assets/img/spot-industrial.svg', alt: '东郊记忆红砖厂房的插画' },
  };

  const MODE_LABEL = { short: '30 秒', standard: '2–3 分钟', deep: '深度' };
  const QA_KINDS = [
    { kind: 'history', label: '这里有什么历史？' },
    { kind: 'best', label: '最值得看什么？' },
    { kind: 'nearby', label: '附近还有什么？' },
    { kind: 'story', label: '讲个有趣的故事？' },
  ];

  let placeId = 'wuhou';
  let mode = 'standard';
  let interest = '历史';
  let playing = false;
  let timer = null;
  let elapsed = 0;
  let duration = 30;

  const body = U.$('#guide-body');
  const placeList = U.$('#place-list');
  const interestTabs = U.$('#interest-tabs');
  const modeTabs = U.$('#mode-tabs');
  const log = U.$('#qa-log');

  const textOf = () => studio.narration(placeId, mode, interest);

  const renderPlace = () => {
    const item = studio.place(placeId);
    U.$('#guide-img').src = PLACES[placeId].img;
    U.$('#guide-img').alt = PLACES[placeId].alt;
    U.$('#guide-name').textContent = item.name;
    U.$('#guide-meta').textContent = `${item.category} · ${item.open} · 建议 ${item.duration} · ${item.ticket ? `门票 ¥${item.ticket}` : '免费'}`;

    placeList.innerHTML = Object.keys(PLACES).map((id) => {
      const place = studio.place(id);
      const active = id === placeId;
      return `
        <button class="member-card ${active ? 'is-active' : ''}" type="button" data-place="${id}" aria-pressed="${active}">
          <span class="avatar avatar-${active ? 'amber' : 'ghost'}">${U.escapeHTML(place.name.slice(0, 1))}</span>
          <div>
            <strong>${U.escapeHTML(place.name)}</strong>
            <small>${U.escapeHTML(place.category)} · ${U.escapeHTML(place.duration)}</small>
          </div>
          <svg class="icon" aria-hidden="true"><use href="#icon-arrow-right"></use></svg>
        </button>`;
    }).join('');

    const interests = ['综合'].concat(item.interests);
    if (!interests.includes(interest)) interest = interests[1] || '综合';
    interestTabs.innerHTML = interests.map((name) => `
      <button class="guide-tab ${name === interest ? 'is-active' : ''}" type="button" data-interest="${U.escapeHTML(name)}" aria-selected="${name === interest}">${U.escapeHTML(name === '综合' ? '综合讲解' : name)}</button>`).join('');
  };

  const renderBody = () => {
    const result = textOf();
    body.innerHTML = result.paragraphs.map((paragraph) => `
      <p><span class="guide-lead">${U.escapeHTML(paragraph.lead)}：</span>${U.escapeHTML(paragraph.text)}</p>`).join('');

    duration = Math.max(12, Math.round(result.paragraphs.reduce((total, item) => total + item.text.length, 0) * 0.19));
    resetAudio();
  };

  const renderMode = () => {
    modeTabs.querySelectorAll('[data-mode]').forEach((tab) => {
      const active = tab.dataset.mode === mode;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', String(active));
    });
  };

  const renderContext = () => {
    const item = studio.place(placeId);
    const index = studio.PLACES.findIndex((place) => place.id === placeId);
    const prev = studio.PLACES[(index + studio.PLACES.length - 1) % studio.PLACES.length];
    const next = studio.PLACES[(index + 1) % studio.PLACES.length];
    const rows = [
      { b: '01', title: '上一站', text: `${prev.name}，到这里大约 20 分钟车程。` },
      { b: '02', title: '当前', text: `${item.name}，建议停留 ${item.duration}。` },
      { b: '03', title: '下一站', text: `${next.name}，从这边过去约 25 分钟。` },
    ];
    U.$('#context-list').innerHTML = rows.map((row) => `
      <li class="analysis-row"><b>${row.b}</b><div><strong>${U.escapeHTML(row.title)}</strong><p>${U.escapeHTML(row.text)}</p></div></li>`).join('');
  };

  const formatTime = (seconds) => {
    const mm = String(Math.floor(seconds / 60)).padStart(2, '0');
    const ss = String(Math.floor(seconds % 60)).padStart(2, '0');
    return `${mm}:${ss}`;
  };

  const paintAudio = () => {
    const ratio = duration ? Math.min(1, elapsed / duration) : 0;
    U.$('#audio-progress').style.width = `${ratio * 100}%`;
    U.$('#audio-time').textContent = `${formatTime(elapsed)} / ${formatTime(duration)}`;
  };

  const resetAudio = () => {
    window.clearInterval(timer);
    timer = null;
    playing = false;
    elapsed = 0;
    paintAudio();
    U.$('#audio-play').innerHTML = '<svg class="icon" aria-hidden="true"><use href="#icon-play"></use></svg>';
    U.$('#audio-play').setAttribute('aria-label', '播放讲解');
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  };

  const toggleAudio = () => {
    const button = U.$('#audio-play');
    if (playing) {
      window.clearInterval(timer);
      playing = false;
      button.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#icon-play"></use></svg>';
      if (window.speechSynthesis) window.speechSynthesis.pause();
      return;
    }

    playing = true;
    button.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#icon-pause"></use></svg>';
    button.setAttribute('aria-label', '暂停讲解');

    if (elapsed === 0 && window.speechSynthesis) {
      try {
        const text = textOf().paragraphs.map((item) => item.text).join(' ');
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'zh-CN';
        utterance.rate = 1;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(utterance);
      } catch {
        /* 浏览器不支持时退回进度模拟。 */
      }
    }

    timer = window.setInterval(() => {
      elapsed += 0.5;
      if (elapsed >= duration) {
        resetAudio();
        U.showToast('讲解播放完了。');
        return;
      }
      paintAudio();
    }, 500);
  };

  const ask = (kind, label) => {
    const question = label || '这里有什么历史？';
    const answer = studio.answer(placeId, kind);
    log.insertAdjacentHTML('afterbegin', `
      <div class="qa-item"><b>你问</b>${U.escapeHTML(question)}</div>
      <div class="qa-item is-answer"><b>拾行 AI</b>${U.escapeHTML(answer)}</div>`);
  };

  const classify = (text) => {
    if (/附近|周边|吃|顺路/.test(text)) return 'nearby';
    if (/值得|最好|必看|推荐/.test(text)) return 'best';
    if (/故事|有趣|传说/.test(text)) return 'story';
    return 'history';
  };

  placeList.addEventListener('click', (event) => {
    const card = event.target.closest('[data-place]');
    if (!card) return;
    placeId = card.dataset.place;
    resetAudio();
    renderPlace();
    renderBody();
    renderContext();
  });

  modeTabs.addEventListener('click', (event) => {
    const button = event.target.closest('[data-mode]');
    if (!button) return;
    mode = button.dataset.mode;
    renderMode();
    renderBody();
    U.showToast(`已切换到${MODE_LABEL[mode]}讲解。`);
  });

  interestTabs.addEventListener('click', (event) => {
    const button = event.target.closest('[data-interest]');
    if (!button) return;
    interest = button.dataset.interest;
    renderPlace();
    renderBody();
  });

  U.$('#audio-play').addEventListener('click', toggleAudio);

  U.$('#qa-chips').innerHTML = QA_KINDS.map((item) => `
    <button class="qa-chip" type="button" data-qa="${item.kind}">${U.escapeHTML(item.label)}</button>`).join('');

  U.$('#qa-chips').addEventListener('click', (event) => {
    const button = event.target.closest('[data-qa]');
    if (!button) return;
    const item = QA_KINDS.find((entry) => entry.kind === button.dataset.qa);
    ask(item.kind, item.label);
  });

  U.$('#qa-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const input = U.$('#qa-input');
    const value = input.value.trim();
    if (!value) {
      U.showToast('先写下想问的问题。');
      return;
    }
    ask(classify(value), value);
    input.value = '';
  });

  renderPlace();
  renderBody();
  renderContext();
  U.$('#audio-note').textContent = window.speechSynthesis ? '语音 · 本机合成' : '语音 · 当前浏览器不支持合成';
})();
