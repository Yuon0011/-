/* 灵感库：导入攻略、匹配成都地点、保存到本地灵感库。 */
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
  const vision = document.createElement('input');
  vision.type='checkbox';
  const consent = document.createElement('label');
  consent.append(vision,' 允许把单张截图发给服务器配置的外部视觉模型（默认本地识别）');
  fileInput.closest('label')?.after(consent);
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
    clearParsed();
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
      ? '截图将发送至项目服务进行本地 OCR，最多 5 MiB'
      : next === 'link'
        ? '链接只用于识别来源，不会抓取整页内容'
        : '发送至项目服务解析，当前支持成都示例地点';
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
      const low = item.verify || item.confidence < 85;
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

  let revision = 0;
  const clearParsed = () => {
    revision++;
    parsed = [];
    renderParsed();
  };
  for (const field of [fileInput, linkArea, textArea]) field.addEventListener('input', clearParsed);

  const parse = async () => {
    clearParsed();
    const current = revision;
    const button = U.$('#parse-btn');
    button.disabled = true;
    button.textContent = '解析中…';
    try {
      const source = sourceOf();
      const payload = {city: '成都'};
      if (mode === 'image') {
        if (!fileInput.files.length || fileInput.files.length>5) throw Error('请选择 1 到 5 张截图');
        payload.images = await Promise.all(Array.from(fileInput.files,f=>SX.ai.readImage(f)));
      } else {
        payload.text = mode === 'link' ? linkArea.value.replace(/https?:\/\/\S+/g, '').trim() : textArea.value.trim();
        if (!payload.text) throw Error('请粘贴攻略正文，或点击填入示例。链接可附在正文后。');
      }
      let data;
      if (location.protocol === 'file:') {
        if (!payload.text) throw Error('截图识别需要启动项目 Python 服务');
        const items = studio.PLACES.filter(p => payload.text.includes(p.name.split(' ')[0]));
        data = {items: items.map(p => ({...p, placeId: p.id, mention: p.name,
          priceCents: null, recommendedDurationMinutes: null})), warnings: ['静态预览未匹配到地点']};
      } else {
        if (payload.images && vision.checked) {
          if(payload.images.length!==1) throw Error('视觉模型一次仅支持一张，请取消勾选改用本地多图解析');
          vision.checked=false;
          ({data}=await SX.ai.request('vision',{city:payload.city,imageBase64:payload.images[0],consent:true}));
        } else ({data} = await SX.ai.request('parse', payload));
      }
      if (current !== revision) return;
      if (data.items.some(i=>i.placeId==='renmin' && i.mention==='人民公园')) {
        const city = prompt('人民公园有同名地点。输入成都保留，上海、郑州或取消将跳过该站。','');
        if (city?.trim()!=='成都') {
          data.items=data.items.filter(i=>i.placeId!=='renmin');
          data.warnings.push('已跳过未确认的成都人民公园');
        }
      }
      parsed = data.items.map(item => {
        const match = item.name.replace(/\s/g, '') === item.mention ? '全名匹配' : '别名匹配';
        const notes = [match + '“' + item.mention + '”', ...(item.reviewReasons || [])];
        if (item.priceCents !== null) notes.push('参考 ¥' + (item.priceCents / 100).toFixed(2));
        if (item.recommendedDurationMinutes !== null) notes.push(item.recommendedDurationMinutes + ' 分钟');
        return {...item, id: item.placeId, source, note: notes.join(' · '), verify: true, confidence: null};
      });
      renderParsed();
      if (!parsed.length) parseList.textContent = data.warnings.join(' ');
      else if (data.warnings.length) parseSummary.textContent += ' · '+data.warnings.join(' ');
      if (data.inputType === 'image') {
        const ocr = document.createElement('p');
        ocr.className = 'panel-note';
        ocr.textContent = data.pages ? data.pages.map((rows,i)=>
          '第 '+(i+1)+' 张 · OCR 识别置信度 '+rows.map(r=>r.text+' ('+(r.confidence*100).toFixed(1)+'%)').join(' / ')
        ).join(' · ') : '截图文字 · '+data.text;
        parseList.prepend(ocr);
      }
    } catch (error) {
      if (current === revision) parseList.textContent = error.message;
    } finally {
      button.disabled = false;
      button.textContent = '重新解析';
    }
  };

  const renderIdeas = () => {
    const ideas = studio.state().ideas;
    const list = U.$('#idea-list');
    const verify = ideas.filter((idea) => idea.confidence < 85).length;
    const sources = new Set(ideas.flatMap(idea => (idea.sources || [idea.source]).map(s => s.type))).size;
    U.$('#import-count').textContent = '已收藏 ' + ideas.length + ' 个不同地点';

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
          <small>${U.escapeHTML((idea.sources || [idea.source]).map(s => s.type).join(' / '))} · ${U.escapeHTML(idea.at)} · ${idea.confidence < 85 ? '待核实' : `可信度 ${idea.confidence}%`}</small>
          <small>${U.escapeHTML(idea.note || '')}</small>
        </div>
        <button class="icon-btn" type="button" data-remove-idea="${U.escapeHTML(idea.id)}" aria-label="移除"><svg class="icon" aria-hidden="true"><use href="#icon-close"></use></svg></button>
      </article>`).join('');
  };

  const saveIdeas = (items) => {
    const today = new Date();
    const at = today.toLocaleDateString('zh-CN');
    const records = items.map((item, index) => ({
      id: `idea-${Date.now()}-${index}`,
      placeId: item.placeId,
      name: item.name,
      confidence: item.confidence,
      note: item.note,
      source: item.source,
      at,
    }));
    studio.addIdeas(records);
    parsed = parsed.filter(entry => !items.some(saved => saved.placeId === entry.placeId));
    renderParsed();
    renderIdeas();
    U.showToast(`已保存 ${records.length} 个地点，重复地点已合并。`);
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
