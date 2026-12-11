/* 首页：问候语与本地草稿卡片。 */
(() => {
  'use strict';

  const RC = window.RC;
  const U = RC.utils;

  const setGreeting = () => {
    const now = new Date();
    const hour = now.getHours();
    let greeting = '晚上好';
    if (hour < 5) greeting = '夜深了';
    else if (hour < 11) greeting = '早上好';
    else if (hour < 13) greeting = '中午好';
    else if (hour < 18) greeting = '下午好';

    const greetingNode = document.getElementById('greeting');
    const dateNode = document.getElementById('today-label');
    if (greetingNode) greetingNode.textContent = `${greeting}，之遥`;
    if (dateNode) dateNode.textContent = `${now.getMonth() + 1}月${now.getDate()}日 ${U.WEEKDAYS[now.getDay()]}`;
  };

  setGreeting();
  RC.tripStore.renderCards('.home-trip-grid', 2);
})();
