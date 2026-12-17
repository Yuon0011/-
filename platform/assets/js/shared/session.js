/* 本机登录状态：只写 localStorage，刷新与跨页面后仍保持。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const KEY = 'shixing_session_v1';

  const initialOf = (name) => {
    const value = String(name || '').trim();
    if (!value) return '程';
    if (/^[\u3400-\u9fff]/.test(value)) return value.slice(0, 1);
    return value.replace(/\s+/g, '').slice(0, 2).toUpperCase();
  };

  const get = () => {
    const session = U.storage.get(KEY, null);
    if (!session || typeof session !== 'object' || !session.name) return null;
    return session;
  };

  const login = ({ name, account = '', method = 'demo' }) => {
    const session = {
      name: String(name || '同行的旅人').slice(0, 20),
      account: String(account || '').slice(0, 64),
      method: String(method || 'demo'),
      since: new Date().toISOString(),
    };
    U.storage.set(KEY, session);
    return session;
  };

  const logout = () => {
    try {
      window.localStorage.removeItem(KEY);
    } catch {
      /* 隐私模式下可能不可用，忽略即可。 */
    }
  };

  SX.session = {
    KEY,
    get,
    login,
    logout,
    initialOf,
    isLoggedIn: () => Boolean(get()),
    displayName: (fallback = '旅人') => (get() || {}).name || fallback,
  };
})();
