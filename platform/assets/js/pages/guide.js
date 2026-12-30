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

  const MODE_LABEL = { short: '简短', standard: '标准', deep: '深度' };
  const fromPlan = new URLSearchParams(location.search).get('source') === 'algorithm';
  let stops = Object.keys(PLACES);
  if (fromPlan) {
    try {
      const result = JSON.parse(sessionStorage.getItem('planning.singleDay.v1'));
      if (!result?.success || !result.constraints?.satisfied || !result.route.order.length ||
          !result.route.order.every(id => studio.place(id))) throw Error();
      if (result.snapshot) SX.planning.ensureCurrent(result.snapshot);
      stops = result.route.order;
      U.$('.page-head a').href = 'plan.html?source=algorithm';
      if (result.snapshot) {
        const adjust = U.$('a[href="adjust.html"]');
        adjust.href = 'plan.html?source=algorithm#route-editor';
        adjust.parentElement.querySelector('strong').textContent = '闭馆或改动站点时，先核对新路线';
      }
    } catch {
      U.$('#main').innerHTML = '<div class="container panel"><a href="team.html">请返回团队页重新生成最新路线</a></div>';
      return;
    }
  }
  U.$('#guide-count').textContent = (fromPlan ? '本次路线' : '示例路线') + ' · ' + stops.length + ' 站';
  const QA_KINDS = [
    { kind: 'history', label: '这里有什么历史？' },
    { kind: 'best', label: '最值得看什么？' },
    { kind: 'nearby', label: '附近还有什么？' },
    { kind: 'story', label: '讲个有趣的故事？' },
  ];

  let placeId = stops[0];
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

  let revision = 0;
  let narrationText = '';
  const memoryKey = 'sx.guide.'+(studio.room?.code||'demo')+'.'+(studio.room?.seat||'m1');
  const history = new Map(JSON.parse(sessionStorage.getItem(memoryKey)||'[]'));
  const clear = document.createElement('button');
  clear.textContent='清除本站对话';
  clear.className='btn';
  clear.onclick=()=>{history.delete(placeId);sessionStorage.setItem(memoryKey,JSON.stringify([...history])); log.replaceChildren();};
  modeTabs.after(clear);
  const provider = document.createElement('select');
  provider.setAttribute('aria-label','讲解模型');
  for (const [id,label] of [['deepseek','DeepSeek（默认）'],['local','本地资料'],['qwen','Qwen'],['default','服务配置']]) {
    provider.add(new Option(label,id));
  }
  const graph = document.createElement('a');
  graph.href='knowledge.html';
  graph.textContent='探索知识图谱与评测';
  graph.className='btn';
  modeTabs.after(provider,graph);
  provider.onchange = () => {resetAudio();renderBody();};
  function requestNarration(question) {
    const index = stops.indexOf(placeId);
    if (location.protocol === 'file:') {
      const kind = QA_KINDS.find(item => item.label === question)?.kind;
      const text = question ? studio.answer(placeId, kind) :
        studio.narration(placeId, mode, interest).paragraphs.map(p => p.text).join(' ');
      return {data: {text, sources: ['studio.js']}, meta: {engine: 'preview'}};
    }
    return SX.ai.request('narration', {
      planId: fromPlan ? 'plan_single_day' : 'plan_chengdu_001',
      dayId: 'day_001', city: '成都', tone: '轻松、具体、不要导游腔',
      context: {
        activities: [studio.place(placeId).name], food: [], mode, question,
        provider:provider.value, history:history.get(placeId)||[],
        interests: interest==='综合' ? [] : [interest],
        profileInterests:studio.memberPrefs(studio.MEMBERS.find(m=>m.id===studio.room?.seat)||studio.MEMBERS[0]).interests,
        previous: stops[index - 1], next: stops[index + 1],
      },
    });
  }

  const renderPlace = () => {
    const item = studio.place(placeId);
    const picture = PLACES[placeId];
    U.$('#guide-img').src = picture?.img || 'assets/img/dest-chengdu.svg';
    U.$('#guide-img').alt = picture?.alt || '成都城市插画';
    U.$('#guide-name').textContent = item.name;
    U.$('#guide-meta').textContent = `示例 · ${item.category} · ${item.open} · 建议 ${item.duration} · ${item.ticket ? `门票 ¥${item.ticket}` : '免费'}`;

    placeList.innerHTML = stops.map((id) => {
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

  const renderBody = async () => {
    const current = ++revision;
    resetAudio();
    log.replaceChildren();
    narrationText = '';
    const play = U.$('#audio-play');
    play.disabled = true;
    body.textContent = '正在查找讲解资料…';
    try {
      const {data, meta} = await requestNarration();
      if (current !== revision) return;
      narrationText = data.text;
      body.replaceChildren();
      const text = document.createElement('p');
      const seconds = {short:15,standard:35,deep:60}[mode] || 35;
      const speed = Number(localStorage.getItem('sx.charsPerSec')) || 4;
      const chunks = narrationText.match(/[^。！？]+[。！？]?/g) || [];
      let fitted = '';
      for (const chunk of chunks) {
        if (fitted && (fitted+chunk).length > seconds*speed) break;
        fitted += chunk;
      }
      narrationText = fitted || narrationText;
      text.textContent = narrationText;
      const source = document.createElement('small');
      const label = {preview: '静态预览', local: '本地讲解', model: '模型讲解', fallback: '模型不可用，已切换本地讲解'};
      source.textContent = '预计 '+Math.ceil(narrationText.length/speed)+' 秒 · '+label[meta.engine] + ' · 示例资料 ' + data.sources.join('、');
      body.append(text, source);
      if (meta.fallbackReason) source.textContent += ' · 回退原因 '+meta.fallbackReason;
      if (meta.usage) source.textContent += ' · 输入 '+meta.usage.inputTokens+' / 输出 '+meta.usage.outputTokens+' Token';
      duration = Math.max(1, Math.ceil(narrationText.length / speed));
      paintAudio();
      play.disabled = !window.speechSynthesis;
    } catch (error) {
      if (current === revision) body.textContent = error.message;
    }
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
    const index = stops.indexOf(placeId);
    const rows = [
      { b: '01', title: '上一站', text: studio.place(stops[index - 1])?.name || '行程起点' },
      { b: '02', title: '当前', text: item.name + '，建议停留 ' + item.duration },
      { b: '03', title: '下一站', text: studio.place(stops[index + 1])?.name || '行程终点' },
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

  let speech = null;
  const resetAudio = () => {
    speech = null;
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
      button.setAttribute('aria-label', '继续播放');
      window.speechSynthesis.pause();
      return;
    }

    playing = true;
    button.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#icon-pause"></use></svg>';
    button.setAttribute('aria-label', '暂停讲解');

    if (speech) {
      window.speechSynthesis.resume();
    } else {
      const utterance = new SpeechSynthesisUtterance(narrationText);
      speech = utterance;
      utterance.lang = 'zh-CN';
      let started = performance.now(), paused = null;
      utterance.onstart = () => { started = performance.now(); };
      utterance.onpause = () => { paused = performance.now(); };
      utterance.onresume = () => {
        if (paused !== null) started += performance.now() - paused;
        paused = null;
      };
      utterance.onend = () => {
        if (speech === utterance) {
          const secondsPlayed = (performance.now() - started) / 1000;
          if (secondsPlayed > 0) {
            const actual = secondsPlayed;
            localStorage.setItem('sx.charsPerSec',Math.min(9,Math.max(1,narrationText.length/actual)));
            U.$('#audio-note').textContent = '本次播报 '+actual.toFixed(1)+' 秒';
          }
          resetAudio();
        }
      };
      utterance.onerror = () => {
        if (speech !== utterance) return;
        resetAudio();
        U.showToast('语音播放失败，请检查浏览器中文语音支持。');
      };
      window.speechSynthesis.speak(utterance);
    }
    timer = window.setInterval(() => {
      elapsed = Math.min(duration, elapsed + 0.5);
      paintAudio();
    }, 500);
  };

  const mic = U.$('#voice-input'), voiceState = U.$('#voice-state');
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Speech) {
    mic.hidden = false;
    voiceState.textContent = '语音由浏览器识别，可能使用联网服务。请核对文字后再提问。';
    mic.onclick = () => {
      const current = revision;
      resetAudio();
      try {
        const listener = new Speech();
        listener.lang = 'zh-CN';
        mic.disabled = true;
        voiceState.textContent = '正在听，请说出问题…';
        listener.onresult = event => {
          if (current !== revision) return;
          U.$('#qa-input').value = event.results[0][0].transcript;
          voiceState.textContent = '请核对文字后再提问。';
        };
        listener.onerror = () => { voiceState.textContent = '语音识别不可用，请直接输入文字。'; };
        listener.onend = () => {
          mic.disabled = false;
          if (voiceState.textContent.startsWith('正在听')) voiceState.textContent = '识别已结束，可继续输入文字。';
        };
        listener.start();
      } catch {
        mic.disabled = false;
        voiceState.textContent = '无法使用麦克风，请直接输入文字。';
      }
    };
  } else voiceState.textContent = '此浏览器不支持语音识别，请输入文字。';

  const ask = async question => {
    const current = revision;
    const answer = document.createElement('div');
    answer.className = 'qa-item is-answer';
    answer.textContent = '正在查找…';
    const prompt = document.createElement('div');
    prompt.className = 'qa-item';
    prompt.textContent = question;
    log.prepend(prompt, answer);
    try {
      const {data} = await requestNarration(question);
      if (revision !== current) return;
      if (!/^(详细点|然后呢|接着说|还有呢)/.test(question))
        history.set(placeId,[...(history.get(placeId)||[]),question.slice(0,120)].slice(-3));
      sessionStorage.setItem(memoryKey,JSON.stringify([...history]));
      answer.textContent = [data.text, ...data.sources].join(' · ');
      if (window.speechSynthesis) {
        const read = document.createElement('button');
        read.type = 'button';
        read.className = 'qa-chip';
        read.textContent = '朗读回答';
        read.onclick = () => {
          resetAudio();
          const utterance = new SpeechSynthesisUtterance(data.text);
          utterance.lang = 'zh-CN';
          window.speechSynthesis.speak(utterance);
        };
        answer.append(read);
      }
    } catch (error) {
      if (revision !== current) return;
      const kind = QA_KINDS.find(item => item.label === question)?.kind;
      answer.textContent = kind ? '离线示例 · '+studio.answer(placeId,kind)+' · studio.js' :
        '服务暂不可用，可选择历史、附近等预设问题查看离线资料。';
    }
  };

  placeList.addEventListener('click', (event) => {
    const card = event.target.closest('[data-place]');
    if (!card) return;
    placeId = card.dataset.place;
    U.$('#qa-input').value = '';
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
    ask(item.label);
  });

  U.$('#qa-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const input = U.$('#qa-input');
    const value = input.value.trim();
    if (!value) {
      U.showToast('先写下想问的问题。');
      return;
    }
    ask(value);
    input.value = '';
  });

  renderPlace();
  renderBody();
  renderContext();
  U.$('#audio-note').textContent = window.speechSynthesis ? '语音 · 本机合成' : '语音 · 当前浏览器不支持合成';
})();
