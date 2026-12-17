/* 协同路线页：逐日时间轴、预算、成员、清单与邀请。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const D = SX.data;
  const $ = U.$;
  if (U.getParam('source') === 'algorithm') {
    SX.planning.showResult(document.getElementById('main'));
    document.getElementById('main').classList.add('result-ready');
    return;
  }

  const planId = U.getParam('id') || 'chengdu';
  const plan = SX.tripStore.getPlan(planId);

  if (!plan) {
    document.getElementById('main').innerHTML = `
      <div class="container plan-missing">
        <p class="eyebrow">JOURNEY NOT FOUND</p>
        <h1>这段路线走丢了</h1>
        <p>可能是链接里的路线编号不对，先回到我的路线看看。</p>
        <a class="btn btn-primary" href="trips.html">返回我的路线</a>
      </div>`;
    document.title = '路线未找到 · 拾行 AI';
    return;
  }

  const state = {
    activePlanId: plan.id,
    activeDayId: plan.days[0]?.id || null,
  };

  const savePlanState = () => SX.tripStore.persist(plan);

  const setPlanMeta = () => {
    const dateText = plan.startDate
      ? `${U.cnDate(plan.startDate)} – ${U.cnDate(plan.endDate)}`
      : '日期待定';
    $('#plan-meta').innerHTML = `
      <span>${U.icon('icon-calendar')}${U.escapeHTML(dateText)}</span>
      <span>${U.icon('icon-clock')}${plan.daysCount}天${plan.nights}晚</span>
      <span>${U.icon('icon-pin')}${U.escapeHTML(plan.destination)}${plan.region && plan.region !== '目的地待补充' ? ` · ${U.escapeHTML(plan.region)}` : ''}</span>`;
  };

  const renderHeader = () => {
    const status = D.STATUS_META[plan.status === 'custom' ? 'custom' : plan.status] || D.STATUS_META.draft;
    $('#plan-title').textContent = plan.title;
    $('#plan-status').textContent = status.label;
    $('#plan-status').className = `status-pill ${status.className}`;
    $('#save-state-label').textContent = plan.custom ? '草稿 · 已保存到本地' : '已保存到本地';
    setPlanMeta();

    const online = plan.members.filter((member) => member.online).length;
    const pending = plan.members.filter((member) => member.role === '邀请中').length;
    const onlineLabel = $('#online-label');
    const sub = onlineLabel.parentElement.querySelector('span');
    if (pending > 0) {
      onlineLabel.textContent = '等待同伴加入';
      sub.textContent = '邀请链接已生成';
    } else if (online > 1) {
      onlineLabel.textContent = `${online} 人在线`;
      sub.textContent = '一起编辑中';
    } else {
      onlineLabel.textContent = '独自规划中';
      sub.textContent = '随时邀请同伴';
    }

    $('#plan-avatar-stack').innerHTML = plan.members.slice(0, 3)
      .map((member) => `<span class="avatar avatar-${U.escapeHTML(member.color)}" title="${U.escapeHTML(member.name)}">${U.escapeHTML(member.initial)}</span>`)
      .join('');
  };

  const renderMembers = () => {
    $('#member-count-label').textContent = String(plan.members.length);
    $('#member-list').innerHTML = plan.members.map((member) => `
      <li class="member-row">
        <span class="member-avatar-wrap">
          <span class="avatar avatar-${U.escapeHTML(member.color)}">${U.escapeHTML(member.initial)}</span>
          ${member.online ? '<span class="member-online" aria-label="在线"></span>' : ''}
        </span>
        <div>
          <strong>${U.escapeHTML(member.name)}</strong>
          <small>${member.online ? '正在查看这张路线' : member.role === '邀请中' ? '等待接受邀请' : '离线 · 稍后会看到改动'}</small>
        </div>
        <span class="member-role">${U.escapeHTML(member.role)}</span>
      </li>`).join('');
  };

  const renderBudget = () => {
    const budget = plan.budget || { transport: 0, stay: 0, food: 0, ticket: 0, people: 1 };
    const total = D.BUDGET_META.reduce((sum, item) => sum + Number(budget[item.key] || 0), 0);
    const people = Math.max(1, Number(budget.people || 1));

    $('#budget-total').textContent = U.formatMoney(total);
    $('#budget-per-person').textContent = U.formatMoney(Math.round(total / people));

    let cursor = 0;
    const stops = D.BUDGET_META.map((item) => {
      const value = Number(budget[item.key] || 0);
      const start = total ? cursor : 0;
      cursor += total ? (value / total) * 100 : 0;
      return `${item.color} ${start}% ${cursor}%`;
    });
    const ring = $('#budget-ring');
    ring.style.background = total
      ? `conic-gradient(${stops.join(', ')})`
      : 'conic-gradient(#e6dfd1 0 100%)';
    ring.setAttribute('aria-label', `预算合计 ${U.formatMoney(total)}，人均 ${U.formatMoney(Math.round(total / people))}`);

    $('#budget-legend').innerHTML = D.BUDGET_META.map((item) => `
      <li><i class="${item.dot}"></i><span>${item.label}</span><strong>${U.formatMoney(budget[item.key] || 0)}</strong></li>`).join('');
  };

  const updateChecklistProgress = () => {
    const done = plan.checklist.filter((item) => item.done).length;
    const total = plan.checklist.length;
    $('#check-count').textContent = `${done} / ${total}`;
    $('#check-progress-bar').style.width = `${total ? (done / total) * 100 : 0}%`;
  };

  const renderChecklist = () => {
    $('#checklist').innerHTML = plan.checklist.map((item, index) => `
      <label class="check-item">
        <input type="checkbox" data-check-index="${index}" ${item.done ? 'checked' : ''}>
        <span class="check-box"><svg class="icon" aria-hidden="true"><use href="#icon-check"></use></svg></span>
        <span class="check-label">${U.escapeHTML(item.label)}</span>
      </label>`).join('');
    updateChecklistProgress();
  };

  const renderDayTabs = () => {
    $('#day-tabs').innerHTML = plan.days.map((day, index) => {
      const active = day.id === state.activeDayId;
      return `
        <button class="day-tab ${active ? 'is-active' : ''}" type="button" role="tab"
          aria-selected="${active}" data-day-id="${U.escapeHTML(day.id)}" aria-controls="timeline">
          <span>DAY ${U.pad(index + 1)}</span>
          <strong>${U.escapeHTML(day.tabDate || '待定')}</strong>
          <small>${U.escapeHTML(day.weekday || '')}</small>
        </button>`;
    }).join('');
  };

  const timelineItemTemplate = (item) => {
    const type = D.TYPE_META[item.type] || D.TYPE_META.spot;
    return `
      <article class="timeline-item" data-type="${U.escapeHTML(item.type)}">
        <div class="timeline-time">
          <strong>${U.escapeHTML(item.time || '--:--')}</strong>
          <span>${U.escapeHTML(item.duration || '')}</span>
        </div>
        <div class="timeline-node"><span class="node-dot">${U.icon(type.icon)}</span></div>
        <div class="timeline-card">
          <div class="timeline-card-head">
            <div>
              <span class="item-type">${type.label}</span>
              <h3>${U.escapeHTML(item.title)}</h3>
            </div>
            <button class="item-menu" type="button" data-remove-item="${U.escapeHTML(item.id)}" aria-label="移除「${U.escapeHTML(item.title)}」">
              ${U.icon('icon-close')}
            </button>
          </div>
          ${item.note ? `<p class="item-note">${U.escapeHTML(item.note)}</p>` : ''}
          <div class="item-meta">
            ${item.meta ? `<span>${U.icon('icon-pin')}${U.escapeHTML(item.meta)}</span>` : ''}
            ${item.tag ? `<span class="item-tag ${item.tagType || ''}">${U.escapeHTML(item.tag)}</span>` : ''}
          </div>
        </div>
      </article>`;
  };

  const renderTimeline = () => {
    const day = plan.days.find((item) => item.id === state.activeDayId);
    if (!day) return;
    const index = plan.days.findIndex((item) => item.id === day.id);
    $('#day-eyebrow').textContent = `DAY ${U.pad(index + 1)} · ${day.dateLabel}${day.weekday ? ` ${day.weekday}` : ''}`;
    $('#day-title').textContent = day.title;

    if (!day.items.length) {
      $('#timeline').innerHTML = `
        <div class="empty-day">
          <span class="empty-icon">${U.icon('icon-map')}</span>
          <h3>这一天还很空，正好</h3>
          <p>先放一个最想去的地方，或者什么都不排，留给自己随便走走。</p>
        </div>`;
      return;
    }
    $('#timeline').innerHTML = day.items.map(timelineItemTemplate).join('');
  };

  const renderAll = () => {
    renderHeader();
    renderMembers();
    renderBudget();
    renderChecklist();
    renderDayTabs();
    renderTimeline();
    $('#plan-tip').textContent = plan.tip;
    document.title = `${plan.title} · 拾行 AI`;
  };

  const renderInviteDialog = () => {
    $('#invite-link').value = `https://shixing.travel/join/${plan.id}`;
    const rows = plan.members.map((member) => `
      <div class="permission-row">
        <span class="avatar avatar-${U.escapeHTML(member.color)}">${U.escapeHTML(member.initial)}</span>
        <div><strong>${U.escapeHTML(member.name)}</strong><small>${member.role === '创建者' ? '路线创建者' : member.role === '邀请中' ? '等待接受邀请' : '已加入这张路线'}</small></div>
        <span class="role-select">${U.escapeHTML(member.role)}</span>
      </div>`).join('');

    document.querySelector('.invite-permissions').innerHTML = `${rows}
      <button class="permission-row permission-add" type="button" data-action="invite-by-email">
        <span class="avatar avatar-ghost">${U.icon('icon-plus')}</span>
        <div><strong>邀请新的同伴</strong><small>前端原型暂不发送真实邀请</small></div>
        ${U.icon('icon-arrow-right')}
      </button>`;
  };

  const updateActivityHint = () => {
    const index = plan.days.findIndex((day) => day.id === state.activeDayId);
    const day = plan.days[index];
    if (day) $('#activity-day-hint').textContent = `正在编辑 Day ${index + 1} · ${day.dateLabel}，保存后会出现在当前这天。`;
  };

  $('#add-day-btn').addEventListener('click', () => {
    if (plan.days.length >= 14) {
      U.showToast('一次路线最多安排 14 天，太长的路要分几次走。');
      return;
    }
    const index = plan.days.length;
    const start = U.parseISO(plan.startDate);
    const date = start ? U.addDays(start, index) : null;
    const newDay = {
      id: `${plan.id}-extra-${Date.now().toString(36)}`,
      tabDate: date ? U.shortDate(date) : '待定',
      dateLabel: date ? U.cnDate(date) : '日期待定',
      weekday: date ? U.cnWeekday(date) : `第 ${index + 1} 天`,
      title: '新的一天 · 留给惊喜',
      items: [],
    };
    plan.days.push(newDay);
    plan.daysCount = plan.days.length;
    plan.nights = Math.max(0, plan.daysCount - 1);
    if (date) plan.endDate = U.toISO(date);
    state.activeDayId = newDay.id;
    savePlanState();
    renderAll();
    U.showToast('多留了一天，正好可以慢一点。');
  });

  $('#day-tabs').addEventListener('click', (event) => {
    const tab = event.target.closest('[data-day-id]');
    if (!tab) return;
    state.activeDayId = tab.dataset.dayId;
    renderDayTabs();
    renderTimeline();
  });

  $('#timeline').addEventListener('click', (event) => {
    const button = event.target.closest('[data-remove-item]');
    if (!button) return;
    const day = plan.days.find((item) => item.id === state.activeDayId);
    const index = day?.items.findIndex((item) => item.id === button.dataset.removeItem);
    if (!day || index < 0) return;
    const [removed] = day.items.splice(index, 1);
    savePlanState();
    renderTimeline();
    U.showToast(`已移除「${removed.title}」。`);
  });

  $('#optimize-btn').addEventListener('click', () => {
    const day = plan.days.find((item) => item.id === state.activeDayId);
    if (!day || day.items.length < 2) {
      U.showToast('先放两个以上的安排，再来理顺顺序。');
      return;
    }
    day.items.sort((a, b) => a.time.localeCompare(b.time));
    savePlanState();
    renderTimeline();
    U.showToast('已经按时间顺序排好，路上会顺一点。');
  });

  $('#checklist').addEventListener('change', (event) => {
    const checkbox = event.target.closest('input[data-check-index]');
    if (!checkbox) return;
    const item = plan.checklist[Number(checkbox.dataset.checkIndex)];
    if (!item) return;
    item.done = checkbox.checked;
    savePlanState();
    updateChecklistProgress();
    if (item.done) U.showToast(`「${item.label}」划掉了，出发又近一步。`);
  });

  $('#activity-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    const data = new FormData(form);
    const title = String(data.get('title') || '').trim();
    if (!title) return;
    const day = plan.days.find((item) => item.id === state.activeDayId);
    if (!day) return;
    day.items.push({
      id: `item-${Date.now().toString(36)}`,
      time: String(data.get('time') || '15:00'),
      type: String(data.get('type') || 'spot'),
      title,
      note: String(data.get('note') || '').trim(),
      meta: '',
      tag: '刚加入',
      tagType: 'tag-orange',
    });
    day.items.sort((a, b) => a.time.localeCompare(b.time));
    savePlanState();
    form.reset();
    const typeSpot = form.querySelector('input[name="type"][value="spot"]');
    if (typeSpot) typeSpot.checked = true;
    form.querySelector('input[name="time"]').value = '15:00';
    document.getElementById('activity-dialog').close();
    renderAll();
    U.showToast('安排已加进这一天，路线也重新顺好了。');
  });

  $('#copy-invite-link').addEventListener('click', () => {
    U.copyText($('#invite-link').value).then((copied) => {
      U.showToast(copied ? '协作链接已复制，去发给同伴吧。' : '复制失败，请选中链接手动复制。');
    });
  });

  document.addEventListener('sc:dialog-open', (event) => {
    if (event.detail.id === 'invite-dialog') renderInviteDialog();
    if (event.detail.id === 'activity-dialog') updateActivityHint();
  });

  document.addEventListener('click', (event) => {
    const actionButton = event.target.closest('[data-action]');
    if (!actionButton) return;
    if (actionButton.dataset.action === 'share-plan') {
      const link = new URL(`plan.html?id=${encodeURIComponent(plan.id)}`, window.location.href).href;
      U.copyText(`${plan.title} ${link}`).then((copied) => {
        U.showToast(copied ? '路线链接已复制，可以发给同伴了。' : '复制失败，请手动复制浏览器地址。');
      });
    }
    if (actionButton.dataset.action === 'edit-budget') {
      U.showToast('记账功能还在打磨中，当前展示的是一份示例预算。');
    }
    if (actionButton.dataset.action === 'invite-by-email') {
      U.showToast('邮件邀请会在后端接入后开放，现在可以先复制协作链接。');
    }
  });

  renderAll();
})();
