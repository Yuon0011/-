/* 仅编辑草稿。预览通过并确认后才替换当前标签页的已选方案。 */
(() => {
  const {studio} = window.SX;
  function map(root, order, title) {
    const points = order.map(id => studio.place(id).pos);
    const figure = document.createElement('figure');
    figure.className = 'day-map';
    figure.innerHTML = `<svg viewBox="0 0 500 255" role="img" aria-label="按游览顺序编号的站点示意图">
      <polyline fill="none" stroke="currentColor" stroke-width="2.5" stroke-dasharray="6 4"
        points="${points.map(p => [p.x * 5, p.y * 2.8].join(',')).join(' ')}"/>
      ${points.map((p, i) => `<g transform="translate(${p.x * 5} ${p.y * 2.8})">
        <circle r="13" fill="currentColor"/><text y="5" text-anchor="middle" fill="white" font-size="14">${i+1}</text>
      </g>`).join('')}</svg><figcaption></figcaption>`;
    figure.lastElementChild.textContent = '站点示意 · 非导航地图　' + order.map((id, i) => (i + 1) + ' ' + title(id)).join(' → ');
    root.append(figure);
  }

  function render(root, data, {choose, calculate, money, clock, title}) {
    map(root, data.route.order, title);
    const panel = document.createElement('details');
    panel.id = 'route-editor';
    panel.open = location.hash === '#route-editor';
    panel.className = 'day-editor';
    panel.innerHTML = `<summary>调整站点与顺序</summary>
      <p class="panel-note">点击“临时关闭”可自动查找同类替代点，找不到时尝试跳过。确认后原三策略对比会收起，关闭记录保留至下次生成路线。也可以手动增删站点或调整顺序。</p>
      <fieldset><legend>行中调整 · 从最后完成站出发</legend>
      <label>当前位置 <select data-done></select></label>
      <label>当前时间 <input type="time" data-now></label>
      <label>实际出发地<select data-origin><option value="">沿用上一站</option></select></label>
      <label>路线外累计已付（元，不含已列票餐交通）<input type="number" min="0" step="0.01" data-paid></label>
      <details><summary>锁定预约时间</summary><div data-bookings></div></details>
      <button type="button" data-replan>重排剩余路线</button></fieldset>
      <ol></ol>
      <div><select aria-label="可新增地点"></select><button type="button" data-add>加入末尾</button></div>
      <div><button type="button" data-preview>核对调整</button><button type="button" data-apply hidden>确认应用</button></div>
      <p role="status"></p>`;
    root.append(panel);
    const {payload} = data.snapshot;
    const {required} = payload.constraints;
    const closed = data.closed || [];
    const excluded = [...payload.constraints.excluded, ...closed];
    const draft = [...data.route.order];
    const list = panel.querySelector('ol'), choices = panel.querySelector('select[aria-label]');
    const done = panel.querySelector('[data-done]'), now = panel.querySelector('[data-now]');
    const origin = panel.querySelector('[data-origin]'), paid = panel.querySelector('[data-paid]');
    origin.add(new Option('酒店','hotel'));
    for (const p of payload.places) origin.add(new Option(title(p.id),p.id));
    origin.value = data.progress?.location || '';
    paid.value = (data.progress?.extraPaid || 0)/100;
    const booked = {...data.progress?.booked};
    for (const v of data.route.visits) {
      const label = document.createElement('label'), input = document.createElement('input');
      input.type='checkbox';
      input.checked = Object.hasOwn(booked,v.place_id);
      input.onchange=()=>{if(input.checked) booked[v.place_id]=v.start; else delete booked[v.place_id]; refresh();};
      label.append(input,title(v.place_id)+' '+clock(v.start));
      panel.querySelector('[data-bookings]').append(label);
    }
    origin.onchange = paid.oninput = () => refresh();
    const locked = data.progress?.completed.length || 0;
    for (let i=locked;i<draft.length;i++) done.add(new Option(i ? '已完成 '+title(draft[i-1]) : '酒店出发',i));
    now.value = clock(data.progress?.now ?? payload.route.start_time);
    done.onchange = () => { origin.value='';
      draft.splice(0,draft.length,...data.route.order);
      now.value = clock(Math.max(data.progress?.now || 0, Number(done.value) ?
        data.route.visits[Number(done.value)-1].departure : payload.route.start_time));
      refresh();
    };
    now.oninput = () => refresh();
    panel.querySelector('[data-replan]').onclick = () => check(undefined,true);
    const preview = panel.querySelector('[data-preview]'), apply = panel.querySelector('[data-apply]');
    const add = panel.querySelector('[data-add]'), message = panel.querySelector('p[role]');
    let revision = 0;
    function refresh() {
      revision++;
      apply.hidden = true;
      message.textContent = '';
      preview.disabled = draft.join() === data.route.order.join();
      list.replaceChildren();
      draft.forEach((id, i) => {
        const row = document.createElement('li');
        row.textContent = title(id);
        for (const [action, step] of [['上移', -1], ['下移', 1], ['移除', 0]]) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = action;
          button.disabled = step ? !draft[i + step] : required.includes(id);
          if (i < Number(done.value) || (step === -1 && i === Number(done.value))) button.disabled = true;
          button.onclick = () => {
            draft.splice(i, 1);
            if (step) draft.splice(i + step, 0, id);
            refresh();
          };
          row.append(button);
        }
        const report = document.createElement('button');
        report.type = 'button';
        report.textContent = '临时关闭';
        report.disabled = !preview.disabled || i < Number(done.value);
        report.onclick = () => check(id);
        row.append(report);
        list.append(row);
      });
      choices.replaceChildren();
      for (const {id} of payload.places) {
        if (!excluded.includes(id) && !draft.includes(id)) choices.add(new Option(title(id), id));
      }
      choices.disabled = add.disabled = !choices.length;
    }
    add.onclick = () => { draft.push(choices.value); refresh(); };
    preview.onclick = () => check();
    async function check(closedPlaceId, optimize=false) {
      const current = ++revision;
      preview.disabled = true;
      apply.hidden = true;
      message.textContent = '正在复核时间与费用…';
      try {
        const constraints = {...payload.constraints, excluded};
        const n = Number(done.value);
        const minute = now.valueAsNumber/60000;
        if (!Number.isInteger(minute) || minute < (data.progress?.now || 0)) throw Error('请核实当前时间');
        const progress = origin.value || Number(paid.value) || Object.keys(booked).length || n || optimize || data.progress || minute !== payload.route.start_time ?
          {location:origin.value, extraPaid:Math.round(Number(paid.value)*100), booked, completed:data.route.order.slice(0,n), starts:data.route.visits.slice(0,n).map(v=>v.start), now:minute, optimize} : undefined;
        const result = await calculate({...payload, constraints, order: draft, closedPlaceId, progress}, '/api/v1/plans/preview');
        if (revision !== current) return;
        const change = result.change;
        const reason = change ? title(closedPlaceId) + '关闭，' +
          (change.replacementId ? '建议改去' + title(change.replacementId) : '建议跳过此站') + '。\n' : '';
        message.textContent = reason + '原路线 ' + data.route.order.map(title).join(' → ') +
          '\n调整后 ' + result.route.visits.map(v => clock(v.start) + ' ' + title(v.place_id)).join(' → ') +
          '\n团队费用 ' + money(data.costs.total) + ' → ' + money(result.costs.total) +
          '　返程 ' + clock(data.route.end_arrival) + ' → ' + clock(result.route.end_arrival);
        apply.hidden = false;
        apply.onclick = () => {
          const snapshot = change || progress ? {payload, comparison:null} : data.snapshot;
          const blocked = change ? [...closed, closedPlaceId] : closed;
          try { choose({...result, snapshot, closed: blocked, manual: true}); }
          catch (e) { message.textContent = e.message; }
        };
      } catch (e) {
        if (revision === current) message.textContent = e.message;
      } finally {
        if (revision === current) preview.disabled = draft.join() === data.route.order.join();
      }
    }
    refresh();
    if (panel.open) requestAnimationFrame(() => panel.scrollIntoView());
  }
  window.SX.routeTools = {render};
})();
