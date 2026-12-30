/* 单日规划适配器。示例价格、交通仅供联调。 */
(() => {
  'use strict';
  const {studio} = window.SX;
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
    const {required, excluded, conflicts} = studio.decisions();
    if (conflicts.length) throw Error('请先协商并修改选择。' + conflicts.join(' / '));
    let budget = 0;
    const members = studio.MEMBERS.map(member => {
      const pref = studio.memberPrefs(member);
      if (!pref.interests.length) throw Error(member.name + ' 请至少选择一个兴趣');
      const cents = Math.round(pref.budget * 100);
      if (!Number.isSafeInteger(cents) || cents < 0) throw Error('请检查成员预算');
      budget += cents;
      for (const name of [...pref.must, ...pref.excluded]) {
        if (!studio.PLACES.some(p => p.name === name)) throw Error('请重新确认地点 ' + name);
      }
      const weights = dimensions(pref.interests);
      for (const place of studio.PLACES) {
        if (studio.support(place.id, member.id).mine === 'like') weights['like:'+place.id] = 1;
      }
      return {id: member.id, weights, limitCents:cents};
    });
    if (end <= start) throw Error('结束时间须晚于出发时间');
    const places = studio.PLACES.map(candidate);
    const likes = [...new Set(members.flatMap(m => Object.keys(m.weights).filter(k=>k.startsWith('like:'))))];
    for (const k of likes) {
      for (const m of members) m.weights[k] ??= 0;
      for (const p of places) p.features[k] = Number(k === 'like:'+p.id);
    }
    const avoid = studio.MEMBERS.flatMap(m=>studio.memberPrefs(m).avoid);
    const meal = places.find(p=>p.kind==='restaurant');
    const restrictions = ['辣','海鲜','花生','香菜'].filter(i=>avoid.includes(i));
    if (restrictions.length) {
      if (!document.querySelector('#meal-confirm')?.checked && document.querySelector('#day-form'))
        throw Error('请先核实餐厅是否能满足忌口：'+restrictions.join('、')+'。无法确认请勿安排。');
      meal.confirmedAvoid = restrictions;
    }
    // 固定 ID 顺序生成双向示例边，不依赖页面展示顺序或地图像素。
    const nodes = ['hotel', ...places.map(p => p.id).sort()];
    const matrix = (base, step) => Object.fromEntries(nodes.map((a, i) => [a,
      Object.fromEntries(nodes.map((b, j) => [b, i === j ? 0 : base + step * Math.abs(i - j)]))]));
    return {members, places, route: {start_id: 'hotel', end_id: 'hotel', start_time: start, end_by: end},
      travel: {times: matrix(10, 2), costs: matrix(400, 100)},
      constraints: {budget, dietary:restrictions, splitEqually:true, required: [...required], excluded, min_attractions: 1, min_restaurants: 1},
      algorithm: {method: 'alns', objective, seed: 7}};
  }

  function failure(data, payload) {
    const bound = data.diagnostics?.feasibility?.lower_bound;
    if (payload.constraints?.splitEqually && Number.isInteger(bound)) {
      const share = Math.ceil(bound / payload.members.length);
      const low = payload.members.filter(m=>m.limitCents < share);
      if (low.length) return (data.diagnostics.feasibility.reason_code==='TRANSPORT_BUDGET_LOWER_BOUND'?'计入交通后':'')+'预算不足。团队至少需要 '+money(bound)+'，还差 '+money(bound - Math.min(...low.map(m=>m.limitCents))*payload.members.length)+'。'+low.map(
        m=>memberName(m.id)+' 个人上限 '+money(m.limitCents)+'，均摊最多还差 '+money(share-m.limitCents)).join('；');
    }
    const f = data.diagnostics?.feasibility;
    if (data.status === 'SEARCH_TIMEOUT' || f?.status === 'SEARCH_TIMEOUT')
      return '搜索超时，暂未找到可行路线。可以重试或放宽时间限制。';
    if (f?.reason_code === 'TRANSPORT_BUDGET_LOWER_BOUND')
      return '计入交通后至少需要 ' + money(f.lower_bound) + '，还差 ' + money(f.deficit) + '。实际费用可能更高。';
    if (f?.reason_code === 'BUDGET_LOWER_BOUND_EXCEEDED')
      return '预算不足。必要费用至少 ' + money(f.lower_bound) + '，现有 ' + money(f.available) +
        '，至少还差 ' + money(f.deficit) + '。达到下限仍需核对交通和营业时间。';
    if (data.status === 'INTERNAL_ERROR') return '规划服务异常，请稍后重试。';
    return data.error?.message || ((f?.status === 'PROVEN_INFEASIBLE' || f?.status === 'INVALID_INPUT') && f.message) ||
      data.diagnostics?.failure_reason || '规划结果无效，请核对输入。';
  }

  async function calculate(payload, url, compare = false) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const res = await fetch(url, {method: 'POST', signal: controller.signal,
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
      const data = await res.json();
      const valid = p => p?.constraints?.satisfied && p.route?.visits?.length;
      if (!res.ok || (compare
        ? !['SUCCESS', 'PARTIAL_SUCCESS'].includes(data.status) || !data.plans?.length || !data.plans.every(valid)
        : !data.success || !valid(data))) throw Error(failure(data,payload));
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
      <p class="panel-note">全程均摊，按最低个人上限控制。喜欢票增加一个该地点专属兴趣权重，保留票中立，必去和排除为硬约束。</p>
      <p class="panel-note">成都教学样例 · 价格、营业时间及交通均为模拟值。门票按人计，建设巷每人 35 元，酒店往返。</p>
      <label>出发 <input type="time" name="begin" value="08:30" required></label>
      <label>返回截止 <input type="time" name="end" value="22:30" required></label>
      <details><summary>使用已有交通数据（可选）</summary>
        <label>上传含 source、times 和 costs 的 JSON <input type="file" name="traffic" accept=".json"></label>
        <small>需含酒店与全部地点间的分钟数和团队费用（分）。未上传则采用模拟值。</small></details>
      <label>用餐 <select name="meal"><option value="auto">营业时段内</option><option value="lunch">午餐 11–14 点</option><option value="dinner">晚餐 17–20 点</option></select></label>
      <label><input type="checkbox" id="meal-confirm"> 已与餐厅核实全员忌口（模拟演示需手动确认）</label>
      <label>目标 <select name="objective"><option value="compare">同时比较三种策略</option><option value="min">优先照顾最低满意度</option><option value="mean">优先平均满意度</option></select></label>
      <button class="btn btn-primary" type="submit">生成方案</button>
      <p role="alert" style="color:#a63223"></p></form>`;
    const form = root.querySelector('form');
    document.addEventListener('click',e=>{if(e.target.closest('[data-pref=avoid],#ai-confirm')) form.querySelector('#meal-confirm').checked=false;});
    form.onsubmit = async event => {
      event.preventDefault();
      const button = form.querySelector('button'), status = form.querySelector('[role=alert]');
      status.textContent = '';
      button.disabled = true;
      button.textContent = '正在计算…';
      try {
        if (studio.room && sessionStorage.getItem('sx.dirty')) throw Error('请先提交偏好与投票');
        const {begin, end, objective} = form.elements;
        const compare = objective.value === 'compare';
        const payload = buildRequest(minutes(begin.value), minutes(end.value), compare ? 'mean' : objective.value);
        const file = form.elements.traffic.files[0];
        if (file) {
          if (file.size>250000) throw Error('交通文件过大');
          const t = JSON.parse(await file.text());
          if (typeof t?.source!=='string' || !t.source.trim()) throw Error('请注明交通来源');
          const nodes = Object.keys(payload.travel.times);
          for (const a of nodes) for (const b of nodes) for (const field of ['times','costs']) {
            const n = t[field]?.[a]?.[b];
            if (a!==b && (!Number.isSafeInteger(n) || n<0)) throw Error('缺少或无效的交通数据 '+a+' → '+b);
          }
          payload.travel = {source:t.source,times:t.times,costs:t.costs};
        }
        payload.constraints.mealWindow = form.elements.meal.value;
        if (compare) payload.comparison = {strategies: ['balanced', 'mean', 'min'], seed: 7,
          max_iterations: 200, strategy_time_limit: 3, total_time_limit: 9};
        const result = await calculate(payload, compare ? window.PLAN_COMPARE_API_URL || '/api/v1/plans/compare' : endpoint, compare);
        const snapshot = {payload, comparison: compare ? result : null};
        ensureCurrent(snapshot);
        sessionStorage.setItem(key, JSON.stringify(compare ? selectResult(snapshot, 0) : {...result, snapshot}));
        location.assign('plan.html?source=algorithm');
      } catch (e) {
        status.textContent = e.message;
      } finally {
        button.disabled = false;
        button.textContent = '生成方案';
      }
    };
  }

  function ensureCurrent({payload}) {
    const fresh = buildRequest(payload.route.start_time, payload.route.end_by, payload.algorithm.objective);
    fresh.constraints.mealWindow = payload.constraints.mealWindow;
    for (const field of ['members', 'constraints', 'places']) {
      if (JSON.stringify(payload[field]) !== JSON.stringify(fresh[field]))
        throw Error('成员偏好或投票已改变，请回到团队页重新计算。');
    }
  }

  function selectResult(snapshot, index) {
    const p = snapshot.comparison.plans[index];
    const ids = kind => p.route.order.filter(id => snapshot.payload.places.some(x => x.id === id && x.kind === kind));
    return {success: true, route: p.route, costs: p.costs, constraints: p.constraints, snapshot, index,
      satisfaction: {average: p.meanSatisfaction, minimum: p.minimumSatisfaction, members: p.memberSatisfaction},
      recommendation_reasons: p.recommendationReasons,
      recommendations: {attractions: ids('attraction'), restaurants: ids('restaurant')}};
  }

  const title = id => studio.place(id)?.name || id;
  const memberName = id => studio.MEMBERS.find(p => p.id === id)?.name || id;
  function choose(data) {
    ensureCurrent(data.snapshot);
    sessionStorage.setItem(key, JSON.stringify(data));
    location.reload();
  }

  function showComparison(root, data, line) {
    const {comparison} = data.snapshot;
    if (!comparison) return;
    line('h1', '三种策略 · ' + comparison.plans.length + ' 条可行路线');
    line('p', '路线和时间相同的策略已合并。选择路线后，下面的时间表和随行讲解会一起切换。', 'panel-note');
    for (const run of comparison.strategyRuns) {
      if (run.solverStatus !== 'SUCCESS')
        line('p', run.strategyLabel + (run.solverStatus === 'SEARCH_TIMEOUT' ? '搜索超时，可重试' : '计算失败') +
          ' · ' + (run.failureReason || ''), 'plan-warning');
    }
    const grid = document.createElement('div');
    grid.className = 'strategy-grid';
    root.append(grid);
    comparison.plans.forEach((plan, i) => {
      const card = document.createElement('button');
      card.type = 'button';
      card.dataset.plan = i;
      card.setAttribute('aria-pressed', String(i === data.index));
      const scores = plan.memberSatisfaction.map(m => memberName(m.member_id) + ' ' + m.satisfaction.toFixed(3));
      const rows = [plan.strategyLabels.join(' · '), plan.route.order.map(title).join(' → '),
        money(plan.costs.total) + ' · 交通 ' + plan.travelMinutes + ' 分钟 · 等待 ' + plan.waitingMinutes + ' 分钟',
        '平均 ' + plan.meanSatisfaction.toFixed(3) + '　最低 ' + plan.minimumSatisfaction.toFixed(3),
        scores.join(' / '), i === data.index ? '当前方案' : '查看并选用此方案'];
      rows.forEach((value, k) => {
        const row = document.createElement(k === 0 ? 'strong' : 'span');
        row.textContent = value;
        card.append(row);
      });
      card.onclick = () => {
        try { choose(selectResult(data.snapshot, i)); } catch (e) { line('p', e.message, 'plan-warning'); }
      };
      grid.append(card);
    });
  }

  function showResult(main) {
    document.title = '单日规划结果';
    main.innerHTML = `<div class="container"><section class="panel" id="computed">
      <nav><a href="team.html">← 修改成员偏好</a> · <a href="vote.html">修改投票</a></nav></section></div>`;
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
      if (data.snapshot) {
        ensureCurrent(data.snapshot);
        showComparison(root, data, line);
      }
      line('p', '成都 · 周六模拟数据 · ' + (data.manual ? '手动调整' : 'ALNS 计算结果') + ' · 已通过约束检查', 'eyebrow');
      line('h2', '四人同行 · 一日路线');
      line('p', '必去 ' + (constraints.required.ids.map(title).join('、') || '无') +
        '　排除 ' + (constraints.excluded.ids.map(title).join('、') || '无'));
      if (data.closed?.length) line('p', '本次行程已关闭的站点 · ' + data.closed.map(title).join('、'), 'panel-note');
      if (data.snapshot) window.SX.routeTools.render(root, data, {choose, calculate, money, clock, title});
      line('p', '平均满意度 ' + satisfaction.average.toFixed(3) + '　最低满意度 ' + satisfaction.minimum.toFixed(3));
      if (data.snapshot?.payload.travel.source) line('p','交通矩阵来源 · '+data.snapshot.payload.travel.source+'（用户提供，未联网核实）');
      if (data.snapshot?.payload.constraints.splitEqually) line('p','人均约 '+money(Math.ceil(costs.total/data.snapshot.payload.members.length))+' · 四人均摊');
      line('h2', money(costs.total) + ' / 团队预算 ' + money(constraints.budget.limit));
      line('p', '门票 ' + money(costs.attraction) + '　餐饮 ' + money(costs.dining) + '　交通 ' + money(costs.transport));
      line('p', '交通 ' + route.travel_time + ' 分钟 · 等待 ' + route.waiting_time + ' 分钟 · 价格为示例，交通默认模拟', 'panel-note');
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
      if (data.snapshot?.comparison && !data.manual) {
        const plan = data.snapshot.comparison.plans[data.index];
        line('p', plan.strategyLabels.join('、') + (plan.strategies.length > 1 ? '选择了同一条路线。' : '选择了这条路线。'));
        line('p', '包含 ' + plan.attractionCount + ' 个景点和 ' + plan.restaurantCount + ' 个用餐点，预算剩余 ' + money(plan.budgetRemaining) + '。');
        const diff = plan.comparisonToBalanced;
        if (diff) {
          const delta = n => (n > 0 ? '+' : '') + n.toFixed(3);
          line('p', '与均衡方案相比，平均分变化 ' + delta(diff.meanSatisfactionDelta) + '，最低分变化 ' +
            delta(diff.minimumSatisfactionDelta) + '。新增 ' + (diff.addedPlaces.map(title).join('、') || '无') +
            '，移除 ' + (diff.removedPlaces.map(title).join('、') || '无') + '。');
        }
      } else for (const reason of data.recommendation_reasons) line('p', reason);
      const guide = document.createElement('a');
      guide.className = 'btn btn-primary';
      guide.href = 'guide.html?source=algorithm';
      guide.textContent = '按本次路线听讲解';
      root.append(guide);
    } catch (e) {
      root.querySelectorAll(':scope > :not(nav)').forEach(el => el.remove());
      line('p', e.message || '没有可展示的计算结果，请返回团队页生成方案。');
    }
  }

  window.SX.planning = {buildRequest, showResult, ensureCurrent};
  const root = document.getElementById('planner');
  if (root) mount(root);
})();
