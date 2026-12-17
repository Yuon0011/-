/* 共享页面骨架：顶部导航、页脚、移动端导航、图标库与新建路线弹窗。 */
(() => {
  'use strict';

  const SX = window.SX;
  const activePage = document.body.dataset.page || 'home';
  const routeTicker = activePage === 'home' ? `<div class="route-ticker" aria-label="当前进度">
    <span class="ticker-live"><i></i>LIVE ROUTE</span>
    <span class="ticker-code">12 条灵感 <b>→</b> 9 个地点</span>
    <span class="ticker-label">成都 · 2 天 · 4 人同行</span>
    <span class="ticker-tail">正在排第 04 版路线 <b>↗</b></span>
  </div>` : '';
  const headerSlot = document.querySelector('[data-layout="header"]');
  const footerSlot = document.querySelector('[data-layout="footer"]');
  if (!headerSlot || !footerSlot) return;

  headerSlot.outerHTML = `<header class="site-header" id="site-header">
    <div class="header-inner">
      <a class="brand" href="index.html" aria-label="拾行 AI 首页">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 44 44" fill="none">
              <rect width="44" height="44" rx="4" fill="currentColor"/>
              <path d="M9 31V18h9v9h9V13h8" stroke="#F4F5EF" stroke-width="2.6" stroke-linecap="square" stroke-linejoin="miter"/>
              <circle cx="9" cy="31" r="3" fill="#D8FF3E"/>
              <circle cx="35" cy="13" r="3" fill="#FF4D00"/>
            </svg>
        </span>
        <span class="brand-type">
          <strong>拾行</strong>
          <em>SHIXING AI</em>
        </span>
      </a>

      <nav class="main-nav" aria-label="主导航">
        <a href="index.html" data-nav="home">首页</a>
        <a href="inspiration.html" data-nav="inspiration">灵感</a>
        <a href="team.html" data-nav="team">协作</a>
        <a href="trips.html" data-nav="trips">路线</a>
        <a href="guide.html" data-nav="guide">导览</a>
      </nav>

      <div class="header-actions">
        <button class="search-shortcut" type="button" data-action="search-explore" aria-label="搜索目的地">
          <svg class="icon" aria-hidden="true"><use href="#icon-search"></use></svg>
          <span>搜目的地</span>
          <kbd>/</kbd>
        </button>
        <button class="btn btn-primary btn-sm header-cta" type="button" data-open="trip-dialog">
          <svg class="icon" aria-hidden="true"><use href="#icon-plus"></use></svg>
          <span>规划路线</span>
        </button>
        <div class="account-area" data-account></div>
      </div>
    </div>
  </header>` + routeTicker;
  footerSlot.outerHTML = `<footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-brand">
        <a class="brand" href="index.html" aria-label="拾行 AI 首页">
          <span class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 44 44" fill="none">
              <rect width="44" height="44" rx="4" fill="currentColor"/>
              <path d="M9 31V18h9v9h9V13h8" stroke="#F4F5EF" stroke-width="2.6" stroke-linecap="square" stroke-linejoin="miter"/>
              <circle cx="9" cy="31" r="3" fill="#D8FF3E"/>
              <circle cx="35" cy="13" r="3" fill="#FF4D00"/>
            </svg>
          </span>
          <span class="brand-type"><strong>拾行</strong><em>SHIXING AI</em></span>
        </a>
        <p>把收藏变成路线，<br>让每一段旅程都有故事。</p>
      </div>
      <nav class="footer-nav" aria-label="页脚导航">
        <a href="index.html">首页</a>
        <a href="inspiration.html">灵感库</a>
        <a href="team.html">团队协作</a>
        <a href="vote.html">投票与方案</a>
        <a href="trips.html">我的路线</a>
        <a href="explore.html">地点库</a>
        <a href="guide.html">随行导览</a>
        <a href="adjust.html">行程变更</a>
        <a href="memory.html">旅行记录</a>
      </nav>
      <div class="footer-meta">
        <p>拾行 AI · 旅行规划与导览</p>
        <p>路线、地点与偏好都保存在本机</p>
        <p>© 2026 拾行 AI</p>
      </div>
    </div>
  </footer>`;

  document.body.insertAdjacentHTML('beforeend', `<nav class="mobile-tabbar" aria-label="移动端导航">
    <a href="index.html" data-nav="home"><svg class="icon" aria-hidden="true"><use href="#icon-home"></use></svg><span>首页</span></a>
    <a href="inspiration.html" data-nav="inspiration"><svg class="icon" aria-hidden="true"><use href="#icon-spark"></use></svg><span>灵感</span></a>
    <button class="mobile-tab-create" type="button" data-open="trip-dialog" aria-label="新建路线">
      <svg class="icon" aria-hidden="true"><use href="#icon-plus"></use></svg>
    </button>
    <a href="trips.html" data-nav="trips"><svg class="icon" aria-hidden="true"><use href="#icon-map"></use></svg><span>路线</span></a>
    <a href="guide.html" data-nav="guide"><svg class="icon" aria-hidden="true"><use href="#icon-compass"></use></svg><span>导览</span></a>
  </nav>`);
  document.body.insertAdjacentHTML('beforeend', `<dialog class="modal" id="trip-dialog" aria-labelledby="trip-dialog-title">
    <div class="modal-card">
      <button class="modal-close" type="button" data-close aria-label="关闭"><svg class="icon" aria-hidden="true"><use href="#icon-close"></use></svg></button>
      <div class="modal-head">
        <p class="eyebrow">NEW ROUTE</p>
        <h2 id="trip-dialog-title">下一段，绕去哪里？</h2>
        <p>先写下最想去的城市。交通和路线，之后边查边排。</p>
      </div>
      <form id="trip-form" class="modal-form">
        <label class="form-field">
          <span>目的地</span>
          <div class="input-with-icon">
            <svg class="icon" aria-hidden="true"><use href="#icon-pin"></use></svg>
            <input name="destination" type="text" list="destination-list" placeholder="例如：成都、大理、泉州…" maxlength="16" required autocomplete="off">
          </div>
          <datalist id="destination-list">
            <option value="成都"></option>
            <option value="大理"></option>
            <option value="厦门"></option>
            <option value="西安"></option>
            <option value="杭州"></option>
            <option value="重庆"></option>
            <option value="泉州"></option>
            <option value="青岛"></option>
          </datalist>
        </label>

        <div class="form-row">
          <label class="form-field">
            <span>出发日期</span>
            <input name="startDate" id="trip-start-date" type="date" required>
          </label>
          <div class="form-field">
            <span>旅行天数</span>
            <div class="stepper">
              <button type="button" class="stepper-btn" data-step="-1" aria-label="减少一天">−</button>
              <input name="days" id="trip-days" type="number" value="4" min="1" max="14" inputmode="numeric" aria-label="旅行天数">
              <button type="button" class="stepper-btn" data-step="1" aria-label="增加一天">＋</button>
            </div>
          </div>
        </div>

        <fieldset class="form-field">
          <legend>同行的方式</legend>
          <div class="choice-row">
            <label class="choice-card">
              <input type="radio" name="company" value="solo">
              <span class="choice-inner"><svg class="icon" aria-hidden="true"><use href="#icon-user"></use></svg><strong>独自出发</strong><small>一个人也很好</small></span>
            </label>
            <label class="choice-card">
              <input type="radio" name="company" value="together" checked>
              <span class="choice-inner"><svg class="icon" aria-hidden="true"><use href="#icon-users"></use></svg><strong>邀请同伴</strong><small>创建后生成链接</small></span>
            </label>
          </div>
        </fieldset>

        <fieldset class="form-field">
          <legend>这次想要</legend>
          <div class="tag-choices">
            <label><input type="radio" name="style" value="轻松漫游" checked><span>轻松漫游</span></label>
            <label><input type="radio" name="style" value="美食优先"><span>美食优先</span></label>
            <label><input type="radio" name="style" value="自然户外"><span>自然户外</span></label>
            <label><input type="radio" name="style" value="人文古迹"><span>人文古迹</span></label>
          </div>
        </fieldset>

        <div class="modal-actions">
          <p class="modal-hint">创建后仍可随时修改，不会自动发布。</p>
          <button class="btn btn-primary" type="submit">创建路线草稿 <svg class="icon" aria-hidden="true"><use href="#icon-arrow-right"></use></svg></button>
        </div>
      </form>
    </div>
  </dialog>`);
  document.body.insertAdjacentHTML('beforeend', `<div class="toast-region" id="toast-region" role="status" aria-live="polite"></div>`);
  document.body.insertAdjacentHTML('beforeend', `<svg class="svg-sprite" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
    <symbol id="icon-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></symbol>
    <symbol id="icon-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
    <symbol id="icon-close" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></symbol>
    <symbol id="icon-arrow-right" viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"/></symbol>
    <symbol id="icon-arrow-left" viewBox="0 0 24 24"><path d="M20 12H5M11 18l-6-6 6-6"/></symbol>
    <symbol id="icon-arrow-up-right" viewBox="0 0 24 24"><path d="M7 17 17 7M8 7h9v9"/></symbol>
    <symbol id="icon-train" viewBox="0 0 24 24"><rect x="5" y="3" width="14" height="14" rx="4"/><path d="M5 11h14M9 21l2-4m4 4-2-4M9 7h.01M15 7h.01"/></symbol>
    <symbol id="icon-plane" viewBox="0 0 24 24"><path d="M10.5 13.5 3 11V8.5l7 .8 3.2-6.1 2.5.7-1.2 6.3 5.4.7c1 .2 1.7.8 1.7 1.6s-.7 1.4-1.7 1.6l-5.4.7 1.2 6.3-2.5.7-3.2-6.1-7 .8V14l7.5-2.5"/></symbol>
    <symbol id="icon-pin" viewBox="0 0 24 24"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.6"/></symbol>
    <symbol id="icon-bowl" viewBox="0 0 24 24"><path d="M3 11h18c0 5-4 8-9 8s-9-3-9-8Z"/><path d="M8 8c-1.2-1.6.8-2.4 0-4M12 8c-1.2-1.6.8-2.4 0-4M16 8c-1.2-1.6.8-2.4 0-4M7 21h10"/></symbol>
    <symbol id="icon-users" viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.2 2.7-5.5 6-5.5s6 2.3 6 5.5"/><path d="M16 5.2a3 3 0 0 1 0 5.8M17 14.8c2.4.6 4 2.4 4 5.2"/></symbol>
    <symbol id="icon-user" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/></symbol>
    <symbol id="icon-calendar" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></symbol>
    <symbol id="icon-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></symbol>
    <symbol id="icon-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m16.5 7.5-2.2 6.8-6.8 2.2 2.2-6.8 6.8-2.2Z"/></symbol>
    <symbol id="icon-map" viewBox="0 0 24 24"><path d="m3 6 6-2 6 2 6-2v14l-6 2-6-2-6 2V6Z"/><path d="M9 4v14M15 6v14"/></symbol>
    <symbol id="icon-home" viewBox="0 0 24 24"><path d="m4 10 8-7 8 7v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-9Z"/><path d="M9 21v-7h6v7"/></symbol>
    <symbol id="icon-heart" viewBox="0 0 24 24"><path d="M20.8 5.8a5.2 5.2 0 0 0-7.4 0L12 7.2l-1.4-1.4a5.2 5.2 0 1 0-7.4 7.4L12 22l8.8-8.8a5.2 5.2 0 0 0 0-7.4Z"/></symbol>
    <symbol id="icon-star" viewBox="0 0 24 24"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z"/></symbol>
    <symbol id="icon-share" viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.5 6.8-4M8.6 13.5l6.8 4"/></symbol>
    <symbol id="icon-swap" viewBox="0 0 24 24"><path d="M4 7h15m-4-4 4 4-4 4M20 17H5m4-4-4 4 4 4"/></symbol>
    <symbol id="icon-edit" viewBox="0 0 24 24"><path d="m14.5 5.5 4 4M4 20l1-5L16 4a2.8 2.8 0 0 1 4 4L9 19l-5 1Z"/></symbol>
    <symbol id="icon-link" viewBox="0 0 24 24"><path d="M10 13.5a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1.2 1.2"/><path d="M14 10.5a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1.2-1.2"/></symbol>
    <symbol id="icon-check" viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 6.5"/></symbol>
    <symbol id="icon-spark" viewBox="0 0 24 24"><path d="M12 2.5c.6 5.5 2.8 7.7 8.3 8.3-5.5.6-7.7 2.8-8.3 8.3-.6-5.5-2.8-7.7-8.3-8.3 5.5-.6 7.7-2.8 8.3-8.3Z"/><path d="M19 16.5c.2 2 1 2.8 3 3-2 .2-2.8 1-3 3-.2-2-1-2.8-3-3 2-.2 2.8-1 3-3Z"/></symbol>
    <symbol id="icon-bed" viewBox="0 0 24 24"><path d="M3 19V7M3 16h18v3M21 16v-4a3 3 0 0 0-3-3H9v7"/><path d="M6 9h.01"/></symbol>
    <symbol id="icon-wallet" viewBox="0 0 24 24"><rect x="3" y="6" width="18" height="14" rx="3"/><path d="M3 10h18M16 14h2"/></symbol>
    <symbol id="icon-filter" viewBox="0 0 24 24"><path d="M4 6h16M7 12h10M10 18h4"/></symbol>
    <symbol id="icon-ticket" viewBox="0 0 24 24"><path d="M3 8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2 2.5 2.5 0 0 0 0 5 2 2 0 0 1-2 2H5a2 2 0 0 1-2-2 2.5 2.5 0 0 0 0-5Z"/><path d="M14 6v2M14 11v2M14 16v2"/></symbol>
    <symbol id="icon-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></symbol>
    <symbol id="icon-image" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9" r="1.5"/><path d="m4 17 5-5 4 4 3-3 4 4"/></symbol>
    <symbol id="icon-upload" viewBox="0 0 24 24"><path d="M12 16V4m-5 5 5-5 5 5"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></symbol>
    <symbol id="icon-play" viewBox="0 0 24 24"><path d="m8 5 11 7-11 7V5Z"/></symbol>
    <symbol id="icon-pause" viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></symbol>
    <symbol id="icon-volume" viewBox="0 0 24 24"><path d="M4 9h3l5-4v14l-5-4H4V9Z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/></symbol>
    <symbol id="icon-cloud-rain" viewBox="0 0 24 24"><path d="M6 14a4 4 0 0 1 .6-8 5.5 5.5 0 0 1 10.6 1.4A3.6 3.6 0 0 1 18 14H6Z"/><path d="M8 17.5 7 20M12 17.5 11 20M16 17.5 15 20"/></symbol>
    <symbol id="icon-vote" viewBox="0 0 24 24"><path d="M7 21V10l4-7 2 1-1 5h6.5a2 2 0 0 1 2 2.3l-1.2 7a2 2 0 0 1-2 1.7H7Z"/><path d="M4 10v11"/></symbol>
    <symbol id="icon-book" viewBox="0 0 24 24"><path d="M4 5a2 2 0 0 1 2-2h13v18H6a2 2 0 0 1-2-2V5Z"/><path d="M8 3v18"/></symbol>
    <symbol id="icon-chart" viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M4 20h17"/></symbol>
  </svg>`);

  const navKey = activePage === 'plan' ? 'trips' : activePage;
  document.querySelectorAll('[data-nav]').forEach((link) => {
    const active = link.dataset.nav === navKey;
    link.classList.toggle('is-active', active);
    if (active) link.setAttribute('aria-current', 'page');
  });

  // 账号入口：未登录显示登录 / 注册，已登录显示头像与菜单
  const accountSlot = document.querySelector('[data-account]');
  const escape = SX.utils.escapeHTML;

  const renderAccount = () => {
    if (!accountSlot) return;
    const session = SX.session ? SX.session.get() : null;
    if (!session) {
      accountSlot.innerHTML = `
        <a class="account-login" href="login.html">登录</a>
        <a class="account-signup" href="register.html">注册</a>`;
      return;
    }
    const name = escape(session.name);
    accountSlot.innerHTML = `
      <div class="account">
        <button class="user-chip" type="button" data-account-toggle aria-haspopup="menu" aria-expanded="false" title="${name}" aria-label="当前用户：${name}">${escape(SX.session.initialOf(session.name))}</button>
        <div class="account-pop" role="menu" hidden>
          <p class="account-pop-head"><strong>${name}</strong><span>${escape(session.account || '本机账号')}</span></p>
          <a role="menuitem" href="trips.html">我的路线</a>
          <a role="menuitem" href="explore.html">收藏的周边</a>
          <button role="menuitem" type="button" data-signout>退出登录</button>
        </div>
      </div>`;
  };

  renderAccount();

  document.addEventListener('click', (event) => {
    const toggle = event.target.closest('[data-account-toggle]');
    if (toggle) {
      const pop = toggle.parentElement.querySelector('.account-pop');
      if (pop) {
        const willOpen = pop.hidden;
        pop.hidden = !willOpen;
        toggle.setAttribute('aria-expanded', String(willOpen));
      }
      return;
    }
    const signout = event.target.closest('[data-signout]');
    if (signout) {
      if (SX.session) SX.session.logout();
      SX.utils.showToast('已退出登录。');
      window.setTimeout(() => window.location.reload(), 420);
      return;
    }
    if (!event.target.closest('.account')) {
      document.querySelectorAll('.account-pop').forEach((pop) => {
        pop.hidden = true;
      });
      document.querySelectorAll('[data-account-toggle]').forEach((button) => {
        button.setAttribute('aria-expanded', 'false');
      });
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    document.querySelectorAll('.account-pop').forEach((pop) => {
      pop.hidden = true;
    });
  });

  const header = document.getElementById('site-header');
  const updateHeader = () => header?.classList.toggle('is-scrolled', window.scrollY > 12);
  updateHeader();
  window.addEventListener('scroll', updateHeader, { passive: true });

  const dateInput = document.getElementById('trip-start-date');
  const suggested = SX.utils.toISO(SX.utils.addDays(new Date(), 7));
  if (dateInput) {
    dateInput.min = SX.utils.toISO(new Date());
    dateInput.value = suggested;
  }

  // 弹窗统一开合
  document.addEventListener('click', (event) => {
    const opener = event.target.closest('[data-open]');
    if (opener) {
      event.preventDefault();
      SX.utils.openDialog(opener.dataset.open);
      return;
    }
    const closer = event.target.closest('[data-close]');
    if (closer) {
      event.preventDefault();
      SX.utils.closeDialog(closer);
      return;
    }
    const action = event.target.closest('[data-action="search-explore"]');
    if (action) {
      event.preventDefault();
      window.location.href = 'explore.html?focus=search';
    }
  });

  document.querySelectorAll('dialog').forEach((dialog) => {
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
  });

  document.addEventListener('keydown', (event) => {
    const tag = event.target.tagName;
    const typing = ['INPUT', 'TEXTAREA', 'SELECT'].includes(tag) || event.target.isContentEditable;
    if (event.key === '/' && !typing && !document.querySelector('dialog[open]')) {
      event.preventDefault();
      window.location.href = 'explore.html?focus=search';
    }
  });

  // 新建路线
  const form = document.getElementById('trip-form');
  form?.addEventListener('submit', (event) => {
    event.preventDefault();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    const data = new FormData(form);
    const destination = String(data.get('destination') || '').trim();
    if (!destination) {
      SX.utils.showToast('先写下一个想去的地方吧。');
      return;
    }
    const plan = SX.tripStore.createPlan({
      destination,
      startDate: String(data.get('startDate') || ''),
      daysCount: Math.min(14, Math.max(1, Number(data.get('days') || 4))),
      company: String(data.get('company') || 'together'),
      style: String(data.get('style') || '轻松漫游'),
    });
    sessionStorage.setItem('shixing_flash', '草稿已经建好，先加上第一天的安排吧。');
    window.location.href = `plan.html?id=${encodeURIComponent(plan.id)}`;
  });

  document.querySelectorAll('.stepper-btn').forEach((button) => {
    button.addEventListener('click', () => {
      const input = document.getElementById('trip-days');
      if (!input) return;
      const next = Math.min(14, Math.max(1, Number(input.value || 4) + Number(button.dataset.step || 0)));
      input.value = String(next);
    });
  });

  // 跨页面提示
  const flash = sessionStorage.getItem('shixing_flash');
  if (flash) {
    sessionStorage.removeItem('shixing_flash');
    window.setTimeout(() => SX.utils.showToast(flash), 250);
  }

  // 从全站搜索入口跳到探索页后自动聚焦
  const focusTarget = new URLSearchParams(window.location.search).get('focus');
  if (focusTarget === 'search') {
    window.setTimeout(() => document.getElementById('explore-query')?.focus(), 150);
  }
})();
