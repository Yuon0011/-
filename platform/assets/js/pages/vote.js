/* 决策：地点投票、支持度统计与三套方案的选择。 */
(() => {
  'use strict';

  const SX = window.SX;
  const U = SX.utils;
  const studio = SX.studio;

  const SHOW = ['renmin', 'wuhou', 'kuanzhai', 'panda', 'qingcheng', 'dongjiao', 'jiuyan', 'jianshe'];
  const VOTE_LABELS = { like: '喜欢', must: '必须安排', hold: '暂时保留', no: '不感兴趣' };

  const voteList = U.$('#vote-list');
  const proposalGrid = U.$('#proposal-grid');

  const renderVotes = () => {
    const state = studio.state();
    voteList.innerHTML = SHOW.map((id) => {
      const place = studio.place(id);
      const support = studio.support(id);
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

    const voted = Object.keys(state.votes).length;
    const scored = SHOW.map((id) => ({ id, support: studio.support(id) }));
    const top = scored.slice().sort((a, b) => b.support.score - a.support.score)[0];
    const split = scored.filter((item) => item.support.counts.no > 0 && item.support.counts.like > 0).length;

    U.$('#stat-voted').textContent = String(voted);
    U.$('#stat-top').textContent = top ? `${top.support.score}%` : '—';
    U.$('#stat-split').textContent = String(split);
    U.$('#vote-summary').textContent = `${4 + (voted ? 0 : 0)} 人参与 · 我已投 ${voted}`;
  };

  const renderProposals = () => {
    const chosen = studio.state().chosen;
    proposalGrid.innerHTML = studio.PROPOSALS.map((proposal) => `
      <article class="proposal-card ${proposal.id === chosen ? 'is-chosen' : ''}" data-proposal="${proposal.id}">
        <span class="proposal-tag">${proposal.tag}</span>
        <h3>${U.escapeHTML(proposal.name)}</h3>
        <p class="panel-note">${U.escapeHTML(proposal.desc)}</p>
        <div class="proposal-metrics">
          <div class="proposal-metric"><span>人均预算</span><strong>¥${proposal.budget}</strong></div>
          <div class="proposal-metric"><span>行程天数</span><strong>${proposal.days} 天</strong></div>
          <div class="proposal-metric"><span>覆盖地点</span><strong>${proposal.spots} 个</strong></div>
          <div class="proposal-metric"><span>路上时间</span><strong>${proposal.transit} 分钟</strong></div>
          <div class="proposal-metric"><span>满足度</span><strong>${proposal.satisfaction}%</strong></div>
        </div>
        <button class="btn ${proposal.id === chosen ? 'btn-primary' : 'btn-soft'} btn-sm" type="button" data-choose="${proposal.id}">
          ${proposal.id === chosen ? '已选中这套' : '选中这套'}
        </button>
      </article>`).join('');

    const current = studio.PROPOSALS.find((item) => item.id === chosen);
    if (current) {
      U.$('#proposal-note').textContent = `当前方案：${current.name} · 人均 ¥${current.budget}`;
      U.$('#route-link').href = `plan.html?id=chengdu&proposal=${current.id}`;
    }
  };

  voteList.addEventListener('click', (event) => {
    const button = event.target.closest('[data-vote]');
    if (!button) return;
    const card = button.closest('[data-place]');
    studio.vote(card.dataset.place, button.dataset.vote);
    renderVotes();
  });

  proposalGrid.addEventListener('click', (event) => {
    const button = event.target.closest('[data-choose]');
    if (!button) return;
    studio.patch({ chosen: button.dataset.choose });
    renderProposals();
    const proposal = studio.PROPOSALS.find((item) => item.id === button.dataset.choose);
    U.showToast(`已选「${proposal.name}」，可以生成路线了。`);
  });

  renderVotes();
  renderProposals();
})();
