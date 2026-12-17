/* 旅行记录：时间轴、照片墙与分享卡。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;

  const DAYS = [
    {
      day: 'DAY 01',
      title: '喝茶、红墙和一碗甜水面',
      text: '上午在人民公园坐到中午，下午去武侯祠，晚上沿着九眼桥的河走了一段。',
    },
    {
      day: 'DAY 02',
      title: '早起看熊猫，傍晚看厂房',
      text: '七点半进熊猫基地，下午去东郊记忆，临走前在建设巷吃了一轮小吃。',
    },
  ];

  const PHOTOS = [
    { src: 'assets/img/spot-tea.svg', cap: '人民公园 · 鹤鸣茶社' },
    { src: 'assets/img/spot-temple.svg', cap: '武侯祠 · 红墙夹道' },
    { src: 'assets/img/spot-panda.svg', cap: '熊猫基地 · 月亮产房' },
    { src: 'assets/img/spot-industrial.svg', cap: '东郊记忆 · 旧厂房' },
    { src: 'assets/img/food-spread.svg', cap: '建设巷 · 小吃一轮' },
    { src: 'assets/img/spot-alley.svg', cap: '宽窄巷子 · 青瓦' },
    { src: 'assets/img/spot-mountain.svg', cap: '青城山 · 雨后' },
    { src: 'assets/img/dest-chengdu.svg', cap: '回程 · 茶山' },
  ];

  const timeline = U.$('#memory-timeline');
  const photos = U.$('#photo-grid');

  timeline.innerHTML = DAYS.map((day) => `
    <li class="memory-day">
      <b>${day.day}</b>
      <div>
        <strong>${U.escapeHTML(day.title)}</strong>
        <p>${U.escapeHTML(day.text)}</p>
      </div>
    </li>`).join('');

  photos.innerHTML = PHOTOS.map((photo) => `
    <figure>
      <img src="${photo.src}" alt="${U.escapeHTML(photo.cap)}">
      <figcaption>${U.escapeHTML(photo.cap)}</figcaption>
    </figure>`).join('');

  const applied = (SX.studio.state().applied || []).length;
  U.$('#stat-changes').textContent = `${Math.max(2, applied)} 次`;

  const shareText = () => {
    const card = U.$('#share-card');
    return `${card.querySelector('h3').textContent}｜${card.querySelector('p').textContent} ${U.$('#share-link').value}`;
  };

  U.$('#copy-share')?.addEventListener('click', async () => {
    const ok = await U.copyText(shareText());
    U.showToast(ok ? '文案已复制，可以发到群里了。' : '复制失败，请手动选择文本。');
  });

  U.$('#copy-link')?.addEventListener('click', async () => {
    const ok = await U.copyText(U.$('#share-link').value);
    U.showToast(ok ? '分享链接已复制。' : '复制失败，请手动选择文本。');
  });
})();
