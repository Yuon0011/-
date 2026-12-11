/* 登录 / 注册：演示校验、验证码倒计时与通行证联动。 */
(() => {
  'use strict';

  const RC = window.RC;
  const U = RC.utils;
  const DEMO = { account: 'demo@detour.cn', password: '123456', name: '林之遥' };
  const SAFE_PAGES = ['index.html', 'trips.html', 'transport.html', 'explore.html', 'plan.html'];
  const PHONE_RE = /^1[3-9]\d{9}$/;
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  const STRENGTH_LABELS = ['还没开始', '有点弱', '一般', '结实', '很稳'];

  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const resetForm = document.getElementById('reset-form');

  let registerCode = '';
  let resetCode = '';

  const normalizePhone = (value) => String(value || '').replace(/[\s-]/g, '');
  const inputOf = (form, name) => form?.querySelector(`[name="${name}"]`) || null;
  const fieldOf = (form, name) => inputOf(form, name)?.closest('.form-field') || null;

  const setError = (field, message) => {
    if (!field) return;
    field.classList.toggle('is-invalid', Boolean(message));
    const box = field.querySelector('[data-error]');
    if (box) {
      box.hidden = !message;
      box.textContent = message || '';
    }
    const input = field.querySelector('input');
    if (input) input.setAttribute('aria-invalid', message ? 'true' : 'false');
  };

  const validateAccount = (value) => {
    const raw = String(value || '').trim();
    if (!raw) return '先填手机号或邮箱。';
    if (!PHONE_RE.test(normalizePhone(raw)) && !EMAIL_RE.test(raw)) return '手机号或邮箱的格式不太对，再检查一遍。';
    return '';
  };

  const validatePhone = (value) => {
    const raw = String(value || '').trim();
    if (!raw) return '先填手机号。';
    return PHONE_RE.test(normalizePhone(raw)) ? '' : '手机号应该是 11 位、以 1 开头。';
  };

  const validateNickname = (value) => {
    const raw = String(value || '').trim();
    if (!raw) return '给自己起个昵称吧。';
    if (raw.length > 12) return '昵称最多 12 个字。';
    return '';
  };

  const validateRegisterPassword = (value) => {
    const password = String(value || '');
    if (password.length < 8) return '至少 8 位，路上才稳。';
    if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) return '要同时包含字母和数字。';
    return '';
  };

  const scorePassword = (value) => {
    const password = String(value || '');
    if (!password) return 0;
    let score = 0;
    if (password.length >= 8) score += 1;
    if (/[A-Za-z]/.test(password) && /\d/.test(password)) score += 1;
    if (password.length >= 12) score += 1;
    if (/[^A-Za-z0-9]/.test(password) || (/[a-z]/.test(password) && /[A-Z]/.test(password))) score += 1;
    return Math.max(1, Math.min(4, score));
  };

  const nameFromAccount = (account) => {
    const value = String(account || '').trim();
    if (value.toLowerCase() === DEMO.account) return DEMO.name;
    if (value.includes('@')) {
      const prefix = value.split('@')[0].replace(/[._-]+/g, ' ').trim();
      return prefix ? prefix.slice(0, 12) : '同行的旅人';
    }
    return '同行的旅人';
  };

  const safeRedirect = (fallback = 'index.html') => {
    const target = U.getParam('redirect');
    if (!target) return fallback;
    const base = target.split('?')[0].replace(/^\.\//, '');
    return SAFE_PAGES.includes(base) ? target : fallback;
  };

  const setLoading = (form, loading, label) => {
    const button = form.querySelector('[data-submit]');
    const text = form.querySelector('[data-submit-text]');
    if (!button || !text) return;
    if (!text.dataset.idle) text.dataset.idle = text.textContent;
    button.disabled = loading;
    text.textContent = loading ? label : text.dataset.idle;
  };

  const enter = (session, message) => {
    RC.session.login(session);
    try {
      sessionStorage.setItem('raocheng_flash', message);
    } catch {
      /* sessionStorage 不可用时跳过提示。 */
    }
    window.location.href = safeRedirect();
  };

  const startCountdown = (button) => {
    if (button.disabled) return;
    const idle = button.dataset.idle || button.textContent;
    button.dataset.idle = idle;
    let left = 60;
    button.disabled = true;
    button.textContent = `${left}s 后重发`;
    const timer = window.setInterval(() => {
      left -= 1;
      if (left <= 0) {
        window.clearInterval(timer);
        button.disabled = false;
        button.textContent = idle;
        return;
      }
      button.textContent = `${left}s 后重发`;
    }, 1000);
  };

  const sendCode = (button) => {
    const form = button.closest('form');
    if (!form) return;
    const phone = inputOf(form, 'phone')?.value || '';
    const error = validatePhone(phone);
    setError(fieldOf(form, 'phone'), error);
    if (error) return;

    const code = String(Math.floor(100000 + Math.random() * 900000));
    if (form === registerForm) registerCode = code;
    else resetCode = code;

    const hint = form.querySelector('[data-code-hint]');
    if (hint) hint.textContent = `演示验证码 ${code}`;

    startCountdown(button);
    U.showToast(`演示验证码：${code}，1 分钟内有效。`);
  };

  /* ── 通用交互 ─────────────────────────────────────────── */

  document.querySelectorAll('[data-pw-toggle]').forEach((button) => {
    button.addEventListener('click', () => {
      const input = button.parentElement.querySelector('input');
      if (!input) return;
      const showing = input.type === 'text';
      input.type = showing ? 'password' : 'text';
      button.setAttribute('aria-pressed', String(!showing));
      button.setAttribute('aria-label', showing ? '显示密码' : '隐藏密码');
      input.focus({ preventScroll: true });
    });
  });

  document.querySelectorAll('[data-send-code]').forEach((button) => {
    button.addEventListener('click', () => sendCode(button));
  });

  document.querySelectorAll('form').forEach((form) => {
    form.querySelectorAll('.auth-field').forEach((field) => {
      field.querySelector('input')?.addEventListener('input', () => setError(field, ''));
    });
  });

  document.querySelectorAll('[data-terms-link]').forEach((link) => {
    link.addEventListener('click', (event) => {
      event.preventDefault();
      U.showToast(`演示版：《${link.dataset.termsLink}》页面还没写，先用这份演示说明代替。`);
    });
  });

  /* ── 已登录提示 ────────────────────────────────────────── */

  const session = RC.session.get();
  if (session) {
    document.querySelectorAll('[data-session-notice]').forEach((notice) => {
      notice.hidden = false;
      notice.innerHTML = `已经以 <strong>${U.escapeHTML(session.name)}</strong> 的身份登录 · <a href="index.html">回到首页</a> · <button type="button" class="auth-link" data-switch-account>换个账号</button>`;
      notice.querySelector('[data-switch-account]')?.addEventListener('click', () => {
        RC.session.logout();
        window.location.reload();
      });
    });
  }

  /* ── 登录 ──────────────────────────────────────────────── */

  if (loginForm) {
    loginForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const account = inputOf(loginForm, 'account').value.trim();
      const password = inputOf(loginForm, 'password').value;
      const accountError = validateAccount(account);
      const passwordError = password.length >= 6 ? '' : '密码至少 6 位。';

      setError(fieldOf(loginForm, 'account'), accountError);
      setError(fieldOf(loginForm, 'password'), passwordError);
      if (accountError || passwordError) {
        loginForm.querySelector('.is-invalid input')?.focus();
        return;
      }

      setLoading(loginForm, true, '正在核对…');
      window.setTimeout(() => {
        const name = nameFromAccount(account);
        enter(
          { name, account, method: account.includes('@') ? 'email' : 'phone' },
          `欢迎回来，${name}。草稿都还在，接着排。`,
        );
      }, 650);
    });

    loginForm.querySelector('[data-demo]')?.addEventListener('click', () => {
      inputOf(loginForm, 'account').value = DEMO.account;
      inputOf(loginForm, 'password').value = DEMO.password;
      setError(fieldOf(loginForm, 'account'), '');
      setError(fieldOf(loginForm, 'password'), '');
      U.showToast('演示账号已填好，正在进入…');
      window.setTimeout(() => {
        if (typeof loginForm.requestSubmit === 'function') loginForm.requestSubmit();
        else loginForm.dispatchEvent(new Event('submit', { cancelable: true }));
      }, 260);
    });
  }

  /* ── 注册 ──────────────────────────────────────────────── */

  if (registerForm) {
    const nicknameInput = inputOf(registerForm, 'nickname');
    const passwordInput = inputOf(registerForm, 'password');
    const meter = registerForm.querySelector('[data-pw-meter]');
    const meterLabel = registerForm.querySelector('[data-pw-label]');
    const termsBox = registerForm.querySelector('[data-terms]');
    const termsError = registerForm.querySelector('[data-terms-error]');

    const updatePreview = () => {
      const name = (nicknameInput?.value || '').trim() || '新同行者';
      document.querySelectorAll('[data-pass-name]').forEach((node) => {
        node.textContent = name;
      });
      document.querySelectorAll('[data-pass-initial]').forEach((node) => {
        node.textContent = RC.session.initialOf(name);
      });
    };

    const today = new Date();
    document.querySelectorAll('[data-pass-date]').forEach((node) => {
      node.textContent = `${today.getMonth() + 1}月${today.getDate()}日`;
    });

    nicknameInput?.addEventListener('input', updatePreview);
    updatePreview();

    passwordInput?.addEventListener('input', () => {
      const score = scorePassword(passwordInput.value);
      if (meter) meter.dataset.score = String(score);
      if (meterLabel) meterLabel.textContent = `强度：${STRENGTH_LABELS[score]}`;
    });

    const setTermsError = (message) => {
      termsBox?.classList.toggle('is-invalid', Boolean(message));
      if (termsError) {
        termsError.hidden = !message;
        termsError.textContent = message || '';
      }
    };

    registerForm.querySelector('[name="terms"]')?.addEventListener('change', (event) => {
      if (event.target.checked) setTermsError('');
    });

    registerForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const nickname = inputOf(registerForm, 'nickname').value.trim();
      const phone = inputOf(registerForm, 'phone').value.trim();
      const code = inputOf(registerForm, 'code').value.trim();
      const password = inputOf(registerForm, 'password').value;
      const confirm = inputOf(registerForm, 'confirm').value;
      const accepted = Boolean(inputOf(registerForm, 'terms').checked);

      const nicknameError = validateNickname(nickname);
      const phoneError = validatePhone(phone);
      const passwordError = validateRegisterPassword(password);
      let codeError = '';
      if (!registerCode) codeError = '先点“获取验证码”，演示码会显示在页面上。';
      else if (code !== registerCode) codeError = '验证码不对，或已经过期。';
      const confirmError = password && confirm === password ? '' : '两次输入的密码不一样。';

      setError(fieldOf(registerForm, 'nickname'), nicknameError);
      setError(fieldOf(registerForm, 'phone'), phoneError);
      setError(fieldOf(registerForm, 'code'), codeError);
      setError(fieldOf(registerForm, 'password'), passwordError);
      setError(fieldOf(registerForm, 'confirm'), confirmError);
      setTermsError(accepted ? '' : '先把两份说明勾上，再创建通行证。');

      if (nicknameError || phoneError || codeError || passwordError || confirmError || !accepted) {
        registerForm.querySelector('.is-invalid input')?.focus();
        return;
      }

      setLoading(registerForm, true, '正在激活…');
      window.setTimeout(() => {
        const stamp = document.querySelector('[data-pass-stamp]');
        if (stamp) {
          stamp.textContent = '已激活 / ACTIVE';
          stamp.classList.add('is-live');
        }
        enter(
          { name: nickname, account: phone, method: 'phone' },
          `通行证已激活，${nickname}。先去挑一段路线吧。`,
        );
      }, 800);
    });
  }

  /* ── 找回密码 ──────────────────────────────────────────── */

  if (resetForm) {
    resetForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const phone = inputOf(resetForm, 'phone').value.trim();
      const code = inputOf(resetForm, 'code').value.trim();
      const phoneError = validatePhone(phone);
      let codeError = '';
      if (!resetCode) codeError = '先点“获取验证码”。';
      else if (code !== resetCode) codeError = '验证码不对，或已经过期。';

      setError(fieldOf(resetForm, 'phone'), phoneError);
      setError(fieldOf(resetForm, 'code'), codeError);
      if (phoneError || codeError) {
        resetForm.querySelector('.is-invalid input')?.focus();
        return;
      }

      const login = document.getElementById('login-form');
      if (login) {
        inputOf(login, 'account').value = phone;
        inputOf(login, 'password').value = DEMO.password;
      }
      RC.utils.closeDialog(resetForm);
      resetForm.reset();
      resetCode = '';
      const hint = resetForm.querySelector('[data-code-hint]');
      if (hint) hint.textContent = '未获取';
      U.showToast('演示环境：密码已重设为 123456，已经替你填好。');
    });
  }
})();
