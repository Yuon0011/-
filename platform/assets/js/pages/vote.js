/* 决策：地点投票、支持度统计与三套方案的选择。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const SHOW = studio.PLACES.map(p => p.id);
  const voter = U.$('#voter');
  for (const member of studio.MEMBERS) voter.add(new Option(member.name, member.id));
  if (studio.room) { voter.value = studio.room.seat; voter.disabled = true; }
  voter.addEventListener('change', () => renderVotes());
  const VOTE_LABELS = { like: '喜欢', must: '必须安排', hold: '暂时保留', no: '排除' };

  const voteList = U.$('#vote-list');

  const renderVotes = () => {
    U.$('#vote-conflicts').textContent = studio.decisions().conflicts.join(' / ');
    voteList.innerHTML = SHOW.map((id) => {
      const place = studio.place(id);
      const support = studio.support(id, voter.value);
      const mine = support.mine;
      const width = Math.max(6, Math.min(100, support.score));
      return `
        <article class="vote-card" data-place="${id}">
          <div>
            <div class="vote-head">
              <div>
                <h3>${U.escapeHTML(place.name)}</h3>
                <p>${U.escapeHTML(place.category)} · ${place.tags.map((tag) => U.escapeHTML(tag)).join(' / ')}</p>
              </div>
              <span class="tag-chip is-source">${U.escapeHTML(place.source.type)}</span>
            </div>
            <p class="panel-note">${U.escapeHTML(place.note)}</p>
            <div class="vote-support">
              <div class="support-bar"><i style="width:${width}%"></i></div>
              <small>支持度 ${support.score}% · ${support.total} 人已投（喜欢 ${support.counts.like} / 必须 ${support.counts.must} / 保留 ${support.counts.hold} / 不感兴趣 ${support.counts.no}）</small>
            </div>
          </div>
          <div class="vote-actions">
            ${Object.keys(VOTE_LABELS).map((key) => `
              <button class="vote-btn ${mine === key ? 'is-on' : ''}" type="button" data-vote="${key}" aria-pressed="${mine === key}">${VOTE_LABELS[key]}</button>`).join('')}
          </div>
        </article>`;
    }).join('');

    const voted = SHOW.filter(id => studio.support(id, voter.value).mine).length;
    const scored = SHOW.map((id) => ({ id, support: studio.support(id, voter.value) }));
    const top = scored.slice().sort((a, b) => b.support.score - a.support.score)[0];
    const split = scored.filter((item) => item.support.counts.no > 0 && (item.support.counts.like + item.support.counts.must) > 0).length;

    U.$('#stat-voted').textContent = String(voted);
    U.$('#stat-top').textContent = top ? `${top.support.score}%` : '—';
    U.$('#stat-split').textContent = String(split);
    U.$('#vote-summary').textContent = `本机投票 · 当前已投 ${voted}`;
  };

  voteList.addEventListener('click', (event) => {
    const button = event.target.closest('[data-vote]');
    if (!button) return;
    const card = button.closest('[data-place]');
    studio.vote(card.dataset.place, button.dataset.vote, voter.value);
    renderVotes();
  });

  renderVotes();
})();
