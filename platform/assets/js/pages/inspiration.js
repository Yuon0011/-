/* 灵感库：导入攻略、模拟解析地点、保存到本地灵感库。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const SAMPLE = '成都四天：人民公园喝茶采耳，武侯祠看红墙竹影，宽窄巷子喝咖啡，下午去东郊记忆看展，晚上九眼桥河边走走，临走前建设巷吃一轮小吃。门票都不贵，熊猫基地要早起。';

  const tabs = U.$$('[data-import]');
  const panels = U.$$('[data-import-panel]');
  const textArea = U.$('#import-text');
  const linkArea = U.$('#import-link');
  const fileInput = U.$('#import-file');
  const fileLabel = U.$('#import-file-label');
  const parseList = U.$('#parse-list');
  const parseSummary = U.$('#parse-summary');
  const saveAllBtn = U.$('#save-all-btn');
  const meta = U.$('#import-meta');

  let mode = 'text';
  let parsed = [];

  const sourceOf = () => {
    if (mode === 'image') return { type: '截图', label: '手动上传的攻略截图' };
    if (mode === 'link') {
      const value = (linkArea?.value || '').trim();
      if (/xiaohongshu/i.test(value)) return { type: '小红书', label: '粘贴的小红书链接' };
      if (/douyin/i.test(value)) return { type: '抖音', label: '粘贴的抖音链接' };
      return { type: '链接', label: value ? '粘贴的攻略链接' : '示例链接' };
    }
    return { type: '笔记', label: '粘贴的文字攻略' };
  };

  const setMode = (next) => {
    mode = next;
    tabs.forEach((tab) => {
      const active = tab.dataset.import === next;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', String(active));
    });
    panels.forEach((panel) => {
      panel.hidden = panel.dataset.importPanel !== next;
    });
    meta.textContent = next === 'image'
      ? '截图只在本机解析，不会上传到服务器'
      : next === 'link'
        ? '链接只用于识别来源，不会抓取整页内容'
        : '解析在本机完成，不会上传原文';
  };

  const matchPlaces = (text) => {
    const value = text.toLowerCase();
    const hits = studio.PLACES.filter((place) => {
      const short = place.name.split(' ')[0].replace('·', '');
      if (value.includes(short)) return true;
      if (value.includes(place.category)) return true;
      return place.tags.some((tag) => value.includes(tag.toLowerCase()));
    });
    return hits.length ? hits.slice(0, 6) : studio.PLACES.slice(0, 4);
  };

  const renderParsed = () => {
    if (!parsed.length) {
      parseList.innerHTML = '<p class="panel-note">导入一段攻略后，这里会列出识别到的地点、类型和可信度。</p>';
      parseSummary.textContent = '等待导入';
      saveAllBtn.disabled = true;
      return;
    }

    parseSummary.textContent = `识别到 ${parsed.length} 个地点`;
    saveAllBtn.disabled = false;
    parseList.innerHTML = parsed.map((item) => {
      const low = item.confidence < 85;
      return `
        <article class="parse-card ${low ? 'is-pending' : ''}">
          <div>
            <h3>${U.escapeHTML(item.name)}</h3>
            <p>${U.escapeHTML(item.note)}</p>
            <div class="chip-row">
              <span class="tag-chip is-source">${U.escapeHTML(item.source.type)}</span>
              <span class="tag-chip">${U.escapeHTML(item.category)}</span>
              ${item.tags.map((tag) => `<span class="tag-chip">${U.escapeHTML(tag)}</span>`).join('')}
              ${low ? '<span class="tag-chip is-low">时间 / 门票待核实</span>' : ''}
            </div>
          </div>
          <div>
            <span class="confidence ${low ? 'is-low' : ''}">${low ? '待核实' : `可信度 ${item.confidence}%`}</span>
            <div class="chip-row">
              <button class="btn btn-soft btn-sm" type="button" data-save-idea="${U.escapeHTML(item.id)}">加入灵感库</button>
            </div>
          </div>
        </article>`;
    }).join('');
  };

  const parse = () => {
    const text = mode === 'link' ? (linkArea?.value || '') : (textArea?.value || '');
    if (mode === 'text' && !text.trim()) {
      textArea.value = SAMPLE;
      U.showToast('先放了一段示例文字，可以直接解析。');
    }
    if (mode === 'link' && !text.trim()) {
      linkArea.value = 'https://www.xiaohongshu.com/explore/chengdu-4days';
    }

    const button = U.$('#parse-btn');
    button.disabled = true;
    button.textContent = '解析中…';

    window.setTimeout(() => {
      const source = sourceOf();
      const matched = matchPlaces(mode === 'image' ? '熊猫 宽窄巷子 武侯祠 建设巷' : (textArea?.value || text));
      parsed = matched.map((place, index) => ({
        id: `${place.id}-${Date.now()}-${index}`,
        placeId: place.id,
        name: place.name,
        category: place.category,
        tags: place.tags.slice(0, 2),
        note: place.note,
        confidence: place.confidence,
        verify: place.verify,
        source: { type: source.type, label: source.label },
      }));
      button.disabled = false;
      button.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#icon-spark"></use></svg> 重新解析';
      renderParsed();
      U.showToast(`已解析 ${parsed.length} 个地点，检查一下可信度。`);
    }, 750);
  };

  const renderIdeas = () => {
    const ideas = studio.state().ideas;
    const list = U.$('#idea-list');
    const verify = ideas.filter((idea) => idea.confidence < 85).length;
    const sources = new Set(ideas.map((idea) => idea.source.type)).size;

    U.$('#stat-ideas').textContent = String(ideas.length);
    U.$('#stat-verify').textContent = String(verify);
    U.$('#stat-sources').textContent = String(sources);

    if (!ideas.length) {
      list.innerHTML = '<p class="panel-note">还没有保存的灵感。</p>';
      return;
    }

    list.innerHTML = ideas.map((idea) => `
      <article class="idea-row">
        <span class="avatar avatar-${idea.confidence < 85 ? 'rose' : 'teal'}">${U.escapeHTML(idea.source.type.slice(0, 1))}</span>
        <div>
          <strong>${U.escapeHTML(idea.name)}</strong>
          <small>${U.escapeHTML(idea.source.type)} · ${U.escapeHTML(idea.at)} · ${idea.confidence < 85 ? '待核实' : `可信度 ${idea.confidence}%`}</small>
        </div>
        <button class="icon-btn" type="button" data-remove-idea="${U.escapeHTML(idea.id)}" aria-label="移除"><svg class="icon" aria-hidden="true"><use href="#icon-close"></use></svg></button>
      </article>`).join('');
  };

  const saveIdeas = (items) => {
    const today = new Date();
    const at = `${today.getMonth() + 1}.${U.pad(today.getDate())}`;
    const records = items.map((item, index) => ({
      id: `idea-${Date.now()}-${index}`,
      placeId: item.placeId,
      name: item.name,
      confidence: item.confidence,
      source: item.source,
      at,
    }));
    studio.addIdeas(records);
    parsed = [];
    renderParsed();
    renderIdeas();
    U.showToast(`已加入 ${records.length} 个地点，可以带去协作了。`);
  };

  tabs.forEach((tab) => {
    tab.addEventListener('click', () => setMode(tab.dataset.import));
  });

  U.$('#sample-btn')?.addEventListener('click', () => {
    setMode('text');
    textArea.value = SAMPLE;
    textArea.focus();
  });

  U.$('#parse-btn')?.addEventListener('click', parse);

  fileInput?.addEventListener('change', () => {
    const file = fileInput.files && fileInput.files[0];
    if (!file) return;
    fileLabel.textContent = `${file.name} · 已读取`;
    setMode('image');
    U.showToast('截图已就绪，点击开始解析。');
  });

  saveAllBtn?.addEventListener('click', () => {
    if (!parsed.length) return;
    saveIdeas(parsed);
  });

  parseList.addEventListener('click', (event) => {
    const button = event.target.closest('[data-save-idea]');
    if (!button) return;
    const item = parsed.find((entry) => entry.id === button.dataset.saveIdea);
    if (item) saveIdeas([item]);
  });

  U.$('#idea-list').addEventListener('click', (event) => {
    const button = event.target.closest('[data-remove-idea]');
    if (!button) return;
    studio.removeIdea(button.dataset.removeIdea);
    renderIdeas();
  });

  renderIdeas();
  renderParsed();
})();
