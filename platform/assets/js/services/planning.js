/* 单日规划适配器。示例价格、交通仅供联调。 */
(() => {
  'use strict';
  const {studio, utils} = window.SX;
  const endpoint = window.PLAN_API_URL || '/api/plan';
  const key = 'planning.singleDay.v1';
  const money = n => '¥' + (n / 100).toFixed(2);
  const clock = n => [Math.floor(n / 60), n % 60].map(x => String(x).padStart(2, '0')).join(':');
  const dimensions = tags => Object.fromEntries(studio.INTERESTS.map(t => [t, Number(tags.includes(t))]));

  function minutes(value) {
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(value)) throw Error('请检查时间格式');
    const [h, m] = value.split(':').map(Number);
    return h * 60 + m;
  }

  function candidate(p) {
    // 示例日为周六，跨夜营业只保留当晚部分。
    const [opens, close] = p.open === '全天' ? [0, 1440] :
      p.open.split('（')[0].split('–').map(minutes);
    const duration = Number(p.duration.replace(' 小时', '')) * 60;
    if (!Number.isInteger(duration) || !Number.isInteger(close)) throw Error('请核实营业信息 ' + p.name);
    const base = {id: p.id, features: dimensions(p.interests), opens,
      closes: close < opens ? 1440 : close, duration};
    if (p.kind === 'food') return {...base, kind: 'restaurant', meal_price: 3500, diners: studio.MEMBERS.length};
    return {...base, kind: 'attraction', ticket_prices: studio.MEMBERS.map(() => Math.round(p.ticket * 100))};
  }

  function buildRequest(start, end, objective) {
    const required = new Set(), excluded = [];
    let budget = 0;
    const members = studio.MEMBERS.map(member => {
      const pref = studio.memberPrefs(member);
      if (!pref.interests.length) throw Error(member.name + ' 请至少选择一个兴趣');
      const cents = Math.round(pref.budget * 100);
      if (!Number.isSafeInteger(cents) || cents < 0) throw Error('请检查成员预算');
      budget += cents;
      for (const name of pref.must) {
        const matches = studio.PLACES.filter(p => p.name === name);
        if (matches.length !== 1) throw Error('请重新确认必去地点 ' + name);
        required.add(matches[0].id);
      }
      return {id: member.id, weights: dimensions(pref.interests)};
    });
    for (const [id, vote] of Object.entries(studio.state().votes)) {
      if (vote === 'must') required.add(id);
      if (vote === 'no') excluded.push(id);
    }
    const conflict = excluded.find(id => required.has(id));
    if (conflict) throw Error(studio.place(conflict).name + ' 同时被设为必去和排除，请修改投票或团队偏好');
    if (end <= start) throw Error('结束时间须晚于出发时间');
    const places = studio.PLACES.map(candidate);
    // 固定 ID 顺序生成双向示例边，不依赖页面展示顺序或地图像素。
    const nodes = ['hotel', ...places.map(p => p.id).sort()];
    const matrix = (base, step) => Object.fromEntries(nodes.map((a, i) => [a,
      Object.fromEntries(nodes.map((b, j) => [b, i === j ? 0 : base + step * Math.abs(i - j)]))]));
    return {members, places, route: {start_id: 'hotel', end_id: 'hotel', start_time: start, end_by: end},
      travel: {times: matrix(10, 2), costs: matrix(400, 100)},
      constraints: {budget, required: [...required], excluded, min_attractions: 1, min_restaurants: 1},
      algorithm: {method: 'alns', objective, seed: 7}};
  }

  async function calculate(payload) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const res = await fetch(endpoint, {method: 'POST', signal: controller.signal,
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
      const data = await res.json();
      if (!res.ok || !data.success || !data.constraints?.satisfied || !data.route?.visits?.length)
        throw Error(data.error?.message || data.diagnostics?.failure_reason || '规划结果无效，请检查输入');
      return data;
    } catch (e) {
      if (controller.signal.aborted) throw Error('规划请求超时，请重试');
      if (e instanceof TypeError) throw Error('无法连接规划服务，请检查后端并重试');
      if (e instanceof SyntaxError) throw Error('规划服务没有返回 JSON，请核对接口地址');
      throw e;
    } finally {
      clearTimeout(timer);
    }
  }

  function mount(root) {
    root.innerHTML = `<form class="panel" id="day-form">
      <p class="eyebrow">成都 · 周六 · 单日示例</p><h2>生成同行路线</h2>
      <p class="panel-note">按四人预算合计、兴趣和必去点计算。投票中的必须安排和排除会生效。节奏、交通偏好和避忌仅供讨论。</p>
      <p class="panel-note">交通为模拟数据，建设巷用餐按每人 35 元估算，酒店往返。</p>
      <label>出发 <input type="time" name="begin" value="08:30" required></label>
      <label>返回截止 <input type="time" name="end" value="22:30" required></label>
      <label>目标 <select name="objective"><option value="min">优先照顾最低满意度</option><option value="mean">优先平均满意度</option></select></label>
      <button class="btn btn-primary" type="submit">生成方案</button>
      <p role="alert" style="color:#a63223"></p></form>`;
    const form = root.querySelector('form');
    form.onsubmit = async event => {
      event.preventDefault();
      const button = form.querySelector('button'), status = form.querySelector('[role=alert]');
      status.textContent = '';
      button.disabled = true;
      button.textContent = '正在计算…';
      try {
        const {begin, end, objective} = form.elements;
        const payload = buildRequest(minutes(begin.value), minutes(end.value), objective.value);
        const result = await calculate(payload);
        sessionStorage.setItem(key, JSON.stringify(result));
        location.assign('plan.html?source=algorithm');
      } catch (e) {
        status.textContent = e.message;
      } finally {
        button.disabled = false;
        button.textContent = '生成方案';
      }
    };
  }

  function showResult(main) {
    document.title = '单日规划结果';
    main.innerHTML = `<div class="container"><section class="panel" id="computed">
      <a href="team.html">← 修改成员偏好</a> · <a href="vote.html">修改投票</a></section></div>`;
    const root = main.querySelector('#computed');
    const line = (tag, value, style = '') => {
      const node = document.createElement(tag);
      node.className = style;
      node.textContent = value;
      root.append(node);
    };
    try {
      const data = JSON.parse(sessionStorage.getItem(key));
      if (!data?.success || !data.constraints?.satisfied) throw Error();
      const {route, costs, satisfaction, constraints} = data;
      const title = id => studio.place(id)?.name || id;
      line('p', '成都 · 周六示例 / ALNS 计算结果 · 已通过约束检查', 'eyebrow');
      line('h1', '四人同行 · 一日路线');
      line('p', '平均满意度 ' + satisfaction.average.toFixed(3) + '　最低满意度 ' + satisfaction.minimum.toFixed(3));
      line('h2', money(costs.total) + ' / 团队预算 ' + money(constraints.budget.limit));
      line('p', '门票 ' + money(costs.attraction) + '　餐饮 ' + money(costs.dining) + '　交通 ' + money(costs.transport));
      line('p', '交通 ' + route.travel_time + ' 分钟 · 等待 ' + route.waiting_time + ' 分钟 · 价格与交通为示例', 'panel-note');
      line('h2', clock(constraints.time_window.start_time) + '　酒店出发');
      for (const v of route.visits) {
        const kind = data.recommendations.restaurants.includes(v.place_id) ? '用餐' : '游览';
        line('h3', clock(v.arrival) + '　' + title(v.place_id), 'computed-stop');
        line('p', kind + ' ' + clock(v.start) + ' – ' + clock(v.departure) + ' · 等待 ' + v.waiting + ' 分钟');
      }
      line('h2', clock(route.end_arrival) + '　返回酒店');
      line('h2', '成员满意度');
      for (const m of satisfaction.members) {
        const member = studio.MEMBERS.find(p => p.id === m.member_id);
        line('p', (member?.name || m.member_id) + '　' + m.satisfaction.toFixed(3));
      }
      line('h2', '推荐理由');
      for (const reason of data.recommendation_reasons) line('p', reason);
      const guide = document.createElement('a');
      guide.className = 'btn btn-primary';
      guide.href = 'guide.html?source=algorithm';
      guide.textContent = '按本次路线听讲解';
      root.append(guide);
    } catch {
      root.querySelectorAll(':scope > :not(a)').forEach(el => el.remove());
      line('p', '没有可展示的计算结果，请返回团队页生成方案。');
    }
  }

  window.SX.planning = {buildRequest, showResult};
  const root = document.getElementById('planner');
  if (root) mount(root);
})();
