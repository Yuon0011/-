// Start the project HTTP server before running this test.
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const baseURL = process.argv[2] || 'http://127.0.0.1:8000';
const out = process.argv[3];
if (out) fs.mkdirSync(out, {recursive:true});
(async () => {
  const browser = await chromium.launch({channel:'msedge', headless:true});
  try {
    const page = await browser.newPage({baseURL, viewport:{width:1280,height:960}});
    page.on('dialog',dialog=>dialog.accept('成都'));
    const errors = [];
    page.on('pageerror', e => { errors.push(e.message); console.error(e.message); });
    page.setDefaultTimeout(15000);
    const open = file => page.goto('/platform/' + file + '.html');
    const submit = () => page.click('#day-form button');
    const saved = () => page.evaluate(() => JSON.parse(sessionStorage.getItem('planning.singleDay.v1')));
    const shot = async (name, selector) => {
      if (out) await page.locator(selector).screenshot({path:out + '/' + name + '.png',style:'.site-header,.mobile-tabbar {visibility:hidden !important}'});
    };
    const compare = async () => {
      let captured;
      await page.route('**/api/v1/plans/compare', async route => {
        const response = await route.fetch();
        captured = {input:route.request().postDataJSON(), result:await response.json()};
        await route.fulfill({response});
      }, {times:1});
      await Promise.all([page.waitForResponse(r => r.url().endsWith('/plans/compare')), submit()]);
      return captured;
    };
    await open('inspiration');
    await page.fill('#import-text','武侯祠门票50元，游玩1.5小时。锦里，锦里古街。');
    await page.click('#parse-btn');
    await page.waitForSelector('[data-save-idea]');
    assert.equal(await page.locator('[data-save-idea]').count(), 2);
    await page.click('#save-all-btn');
    await page.click('#parse-btn');
    await page.waitForSelector('[data-save-idea]');
    await page.click('#save-all-btn');
    assert.equal(await page.innerText('#stat-ideas'),'2');
    await open('team');
    await page.fill('#ai-description','预算500元，喜欢历史和摄影，必去武侯祠，不去锦里');
    await page.click('#ai-pref button[type=submit]');
    await page.click('#ai-confirm');
    assert.equal(await page.inputValue('#pref-budget'), '500');
    await page.click('[data-member=m2]');
    await page.click('[data-pref=must][data-value="锦里古街"]');
    await submit();
    const alert = page.locator('#day-form [role=alert]');
    assert.match(await alert.innerText(), /锦里.*陈屿.*林之遥/);
    await page.reload();
    await submit();
    assert.match(await alert.innerText(), /锦里/);
    await page.click('[data-member=m2]');
    await page.click('[data-pref=must][data-value="锦里古街"]');
    const update = await compare();
    assert(update.input.constraints.excluded.includes('jinli'));
    assert.equal(update.input.constraints.budget, 340000);
    await page.waitForSelector('[data-plan]');
    await open('vote');
    await page.click('[data-place=jinli] [data-vote=must]');
    await page.selectOption('#voter','m3');
    await page.click('[data-place=jinli] [data-vote=no]');
    assert.match(await page.innerText('#vote-conflicts'), /林之遥.*苏满/);
    await page.evaluate(() => { localStorage.clear(); sessionStorage.clear(); });
    await open('team');
    const {input,result} = await compare();
    console.log(result.status, result.plans.map(p => [p.strategies, p.route.order, p.costs.total]));
    assert.equal(result.status,'SUCCESS');
    assert.equal(result.strategyRuns.length,3);
    assert.equal(result.plans.flatMap(p => p.strategies).length,3);
    if (out) {
      fs.writeFileSync(out + '/request.json', JSON.stringify(input,null,2));
      fs.writeFileSync(out + '/response.json', JSON.stringify(result,null,2));
    }
    await page.waitForSelector('[data-plan]');
    assert.equal(await page.locator('[data-plan]').count(),result.plans.length);
    await shot('compare','#computed');
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({width:1280,height:960});
    const index = result.plans.length - 1;
    await Promise.all([page.waitForEvent('load'), page.click('[data-plan="' + index + '"]')]);
    await page.waitForSelector('.computed-stop');
    const plan = await saved();
    assert.deepEqual(plan.route.order,result.plans[index].route.order);
    assert.equal(plan.costs.total, plan.costs.transport + plan.costs.attraction + plan.costs.dining);
    await page.click('.day-editor summary');
    const optional = plan.route.order.findIndex(id => !input.constraints.required.includes(id) && id !== 'jianshe');
    assert(optional >= 0);
    await page.locator('.day-editor li').nth(optional).getByText('移除').click();
    await page.click('[data-preview]');
    await page.waitForSelector('[data-apply]:visible');
    assert.deepEqual((await saved()).route.order,plan.route.order);
    await shot('preview','.day-editor');
    await page.click('[data-apply]');
    await page.waitForSelector('.computed-stop');
    const adjusted = await saved();
    assert.equal(adjusted.route.order.length,plan.route.order.length-1);
    await page.click('a[href="guide.html?source=algorithm"]');
    await page.waitForSelector('#guide-body small');
    assert.deepEqual(await page.locator('#place-list [data-place]').evaluateAll(rows => rows.map(r=>r.dataset.place)),adjusted.route.order);
    if (process.env.P0_VOICE) {
      for (const mode of ['short','standard','deep']) {
        await page.click('[data-mode='+mode+']');
        await page.waitForSelector('#guide-body small');
        await page.evaluate(()=>document.querySelector('#audio-note').textContent='');
        await page.click('#audio-play');
        await page.waitForFunction(()=>document.querySelector('#audio-note').textContent.includes('本次播报'),null,{timeout:65000});
        console.log(mode,await page.innerText('#audio-note'),await page.innerText('#guide-body small'));
      }
    }
    await page.fill('#qa-input','附近还有什么？');
    await page.click('#qa-form button[type=submit]');
    await page.waitForSelector('.qa-item.is-answer:has-text("关联游览点")');
    await shot('guide','#main');
    await page.context().setOffline(true);
    await page.fill('#qa-input','这里有什么历史？');
    await page.click('#qa-form button[type=submit]');
    await page.waitForSelector('.qa-item.is-answer:has-text("离线示例")');
    await page.context().setOffline(false);
    await page.click('a[href*="#route-editor"]');
    await page.waitForSelector('.day-editor[open]');
    await page.click('[data-plan="0"]');
    await page.waitForSelector('[data-plan="0"][aria-pressed=true]');
    if (!await page.locator('.day-editor[open]').count()) await page.click('.day-editor summary');
    const original = await saved();
    await page.locator('.day-editor li').first().getByText('临时关闭').click();
    await page.waitForSelector('[data-apply]:visible');
    await shot('closure','.day-editor');
    assert.deepEqual((await saved()).route.order,original.route.order);
    await page.click('[data-apply]');
    await page.waitForSelector('#computed .panel-note:has-text("已关闭")');
    const changed = await saved();
    assert(!changed.route.order.includes(original.route.order[0]));
    assert.equal(changed.snapshot.comparison,null);
    assert.equal(await page.locator('[data-plan]').count(),0);
    await open('team');
    for (const budget of [339,340]) {
      for (let i=1; i<=4; i++) {
        await page.click('[data-member=m' + i + ']');
        await page.fill('#pref-budget', String(budget / 4));
        await page.locator('#pref-budget').blur();
      }
      const r = await compare();
      const f = r.result.diagnostics.feasibility;
      console.log(budget, r.result.status, f.reason_code);
      if (out) fs.writeFileSync(out + '/budget-' + budget + '.json', JSON.stringify(r.result,null,2));
      if (budget === 339) {
        assert.equal(f.deficit,100);
        await alert.getByText(/还差 ¥1.00/).waitFor();
        await shot('budget','#day-form');
      } else {
        assert.equal(r.result.status, 'PROVEN_INFEASIBLE');
        assert.equal(f.reason_code,'TRANSPORT_BUDGET_LOWER_BOUND');
        await alert.getByText(/计入交通/).waitFor();
        assert.equal(r.result.plans.length,0);
      }
    }
    await page.route('**/api/v1/plans/compare', route => route.fulfill({json:{
      status:'SEARCH_TIMEOUT',plans:[],strategyRuns:[]}}), {times:1});
    await submit();
    await alert.getByText(/搜索超时/).waitFor();
    await page.goto('/platform/plan.html?source=algorithm');
    await page.locator('#computed').getByText(/重新计算/).waitFor();
    assert.equal(await page.locator('.computed-stop').count(),0);
    assert.deepEqual(errors,[]);
    console.log('Report scenarios passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
