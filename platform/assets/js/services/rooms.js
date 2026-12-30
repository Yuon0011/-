(() => {
  const studio = window.SX.studio;
  const room = studio.room;
  const store = sessionStorage;
  const key = 'planning.singleDay.v1';
  const bar = document.createElement('section');
  bar.className = 'panel container';
  bar.style.cssText = 'margin:12px auto;padding:14px;display:flex;align-items:center;flex-wrap:wrap;gap:10px';
  const main = document.querySelector('main') || document.body;
  main.prepend(bar);
  const info = document.createElement('strong'), status = document.createElement('span');
  status.role = 'status';
  bar.append(info);
  let busy = false;
  const dirty = () => store.getItem('sx.dirty');
  function button(label, action) {
    const b = document.createElement('button');
    b.className = 'btn';
    b.textContent = label;
    b.onclick = action;
    bar.append(b);
  }
  function accept(result) {
    const {seat, token, code, version, count, prefs, ballots, plan} = result;
    localStorage.setItem('sx.'+code+seat, JSON.stringify({prefs, ballots, votes: ballots.m1 || {}}));
    store.setItem('sx.room', JSON.stringify({seat, token, code, version, count}));
    localStorage.setItem('sx.last',JSON.stringify({seat, token, code}));
    store.removeItem('sx.dirty');
    if (plan) store.setItem(key, JSON.stringify(plan));
    else store.removeItem(key);
  }
  async function send(action, extra={}, poll=false) {
    if (busy) {
      if (!poll) status.textContent = '同步中，请稍后再试';
      return;
    }
    busy = true;
    try {
      const response = await fetch('/api/v1/rooms', {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({...room, action, ...extra}),signal:AbortSignal.timeout(8000)});
      const result = await response.json();
      if (!response.ok) throw Error(result.message);
      if (poll && result.version === room.version) return;
      if (poll && (dirty() || document.activeElement.matches('input,textarea') ||
          document.querySelector('#route-editor[open]'))) {
        status.textContent = '有团队更新。请记录草稿后载入最新版本。';
        return;
      }
      if (poll && dirty()) return;
      accept(result);
      if (!room || (!result.plan && /plan|guide/.test(location.pathname))) location.assign('team.html');
      else location.reload();
    } catch(e) { status.textContent = e.message; }
    finally { busy = false; }
  }
  if (!room) {
    info.textContent = '单机演示';
    button('创建四人房间',()=>send('create'));
    button('加入房间',()=>{
      const code = prompt('输入团长分享的邀请码')?.trim();
      if (code) send('join',{code});
    });
    const last = JSON.parse(localStorage.getItem('sx.last') || 'null');
    if (last) button('恢复上次房间',()=>send('read',last));
  } else {
    const member = studio.MEMBERS.find(m=>m.id===room.seat);
    info.textContent = member.name+' · '+room.count+'/4 在线房间 · 邀请码 '+room.code+' · v'+room.version;
    button('提交我的偏好和投票',()=>send('save',{prefs:studio.memberPrefs(member),
      votes:studio.state().ballots?.[room.seat] || {}}));
    button('找回过期草稿', async ()=>{
      if (busy || !dirty() || !confirm('载入队友更新并保留我的偏好和投票？请核对后重新提交。')) return;
      const mine = studio.memberPrefs(member), votes = studio.state().ballots?.[room.seat] || {};
      busy = true;
      try {
        const r = await fetch('/api/v1/rooms',{method:'POST', headers:{'Content-Type':'application/json'},
          body:JSON.stringify({...room,action:'read'}),signal:AbortSignal.timeout(8000)});
        const latest = await r.json();
        if (!r.ok) throw Error(latest.message);
        latest.prefs[room.seat]=mine;
        latest.ballots[room.seat]=votes;
        accept({...latest,plan:null});
        store.setItem('sx.dirty','1');
        location.assign('team.html');
      } catch(e) {status.textContent=e.message;}
      finally {busy=false;}
    });
    window.addEventListener('offline',()=>status.textContent='已离线，草稿保存在本机');
    window.addEventListener('online',()=>send('read',{},true));
    button('载入最新版本',()=>{ if (!dirty() || confirm('放弃未提交的修改？')) send('read'); });
    if (room.seat==='m1' && store.getItem(key)) button('发布当前路线',()=>{
      if (dirty()) { status.textContent='先提交偏好再重算'; return; }
      const plan = JSON.parse(store.getItem(key));
      try { window.SX.planning.ensureCurrent(plan.snapshot); }
      catch { status.textContent='路线已过期，请重新规划'; return; }
      send('publish',{plan});
    });
    if (store.getItem(key)) button('查看路线',()=>location.assign('plan.html?source=algorithm'));
    button('返回单机',()=>{store.removeItem('sx.room'); store.removeItem(key); store.removeItem('sx.dirty'); location.assign('team.html');});
    const warn = ()=>status.textContent='有修改待提交，提交后需由团长重新规划并发布。';
    if (dirty()) warn();
    else if (room.count < 4) status.textContent='未入团的席位暂用示例偏好。';

    window.addEventListener('sxdirty',warn);
    setInterval(()=>send('read',{},true),3000);
  }
  bar.append(status);
})();
