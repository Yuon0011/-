/* 通用工具：日期、存储、金额、提示、复制与弹窗。 */
(() => {
  'use strict';

  const SX = window.SX = window.SX || {};
  const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const pad = (number) => String(number).padStart(2, '0');

  const escapeHTML = (value = '') =>
    String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;',
    }[character]));

  const formatMoney = (number) => `¥${Number(number || 0).toLocaleString('zh-CN')}`;

  const startOfToday = () => {
    const date = new Date();
    date.setHours(0, 0, 0, 0);
    return date;
  };

  const addDays = (date, days) => {
    const next = new Date(date);
    next.setDate(next.getDate() + days);
    return next;
  };

  const toISO = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;

  const parseISO = (value) => {
    if (!value) return null;
    const [year, month, day] = String(value).split('-').map(Number);
    if (!year || !month || !day) return null;
    const date = new Date(year, month - 1, day);
    return Number.isNaN(date.getTime()) ? null : date;
  };

  const cnDate = (value, withYear = false) => {
    const date = typeof value === 'string' ? parseISO(value) : value;
    if (!date) return '日期待定';
    return `${withYear ? `${date.getFullYear()}年` : ''}${date.getMonth() + 1}月${date.getDate()}日`;
  };

  const cnWeekday = (value) => {
    const date = typeof value === 'string' ? parseISO(value) : value;
    return date ? WEEKDAYS[date.getDay()] : '';
  };

  const shortDate = (value) => {
    const date = typeof value === 'string' ? parseISO(value) : value;
    return date ? `${date.getMonth() + 1}.${pad(date.getDate())}` : '待定';
  };

  const storage = {
    get(key, fallback) {
      try {
        const value = window.localStorage.getItem(key);
        return value === null ? fallback : JSON.parse(value);
      } catch {
        return fallback;
      }
    },
    set(key, value) {
      try {
        window.localStorage.setItem(key, JSON.stringify(value));
      } catch {
        /* file:// 或隐私模式下可能不可用，交互仍可继续。 */
      }
    },
  };

  const showToast = (message) => {
    const region = document.getElementById('toast-region');
    if (!region) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `
      <svg class="icon" aria-hidden="true"><use href="#icon-check"></use></svg>
      <span>${escapeHTML(message)}</span>`;
    region.appendChild(toast);
    window.setTimeout(() => {
      toast.classList.add('is-leaving');
      window.setTimeout(() => toast.remove(), 300);
    }, 3300);
  };

  const closeDialog = (element) => {
    const dialog = element.closest('dialog');
    if (!dialog) return;
    if (typeof dialog.close === 'function') dialog.close();
    else dialog.removeAttribute('open');
  };

  const openDialog = (id) => {
    const dialog = document.getElementById(id);
    if (!dialog) return;
    if (id === 'trip-dialog') {
      const dateInput = document.getElementById('trip-start-date');
      const suggested = toISO(addDays(startOfToday(), 7));
      if (dateInput) {
        dateInput.min = toISO(startOfToday());
        if (!dateInput.value) dateInput.value = suggested;
      }
    }
    if (typeof dialog.showModal === 'function') {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute('open', '');
    }
    document.dispatchEvent(new CustomEvent('sc:dialog-open', { detail: { id } }));
  };

  const copyText = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      try {
        const textarea = document.createElement('textarea');
        textarea.value = text;
        textarea.setAttribute('readonly', '');
        textarea.style.position = 'fixed';
        textarea.style.left = '-9999px';
        document.body.appendChild(textarea);
        textarea.select();
        const copied = document.execCommand('copy');
        textarea.remove();
        return copied;
      } catch {
        return false;
      }
    }
  };

  const getParam = (name) => new URLSearchParams(window.location.search).get(name);

  const icon = (id, className = 'icon') => `<svg class="${className}" aria-hidden="true"><use href="#${id}"></use></svg>`;

  SX.utils = {
    $, $$, pad, WEEKDAYS, escapeHTML, formatMoney, startOfToday, addDays, toISO, parseISO,
    cnDate, cnWeekday, shortDate, storage, showToast, closeDialog, openDialog, copyText, getParam, icon,
  };
})();
