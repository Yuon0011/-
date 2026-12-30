// Optional browser smoke test. Start the Python server first.
const {chromium} = require('playwright-core');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({channel: 'msedge', headless: true});
  try {
    const page = await browser.newPage({baseURL: process.argv[2] || 'http://127.0.0.1:8000'});
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', e => { console.error(e.message); errors.push(e.message); });
    const submit = async () => {
      await page.selectOption('#day-form [name=objective]', 'min');
      await page.locator('#day-form button').click();
    };
    const alert = page.locator('#day-form [role=alert]');
    async function verify() {
      let body, payload;
      await page.route('**/api/plan', async route => {
        payload = route.request().postDataJSON();
        const response = await route.fetch();
        body = await response.json();
        await route.fulfill({response});
      }, {times: 1});
      await submit();
      await page.waitForSelector('#computed, #day-form [role=alert]:not(:empty)');
      assert.equal(body.success, true, JSON.stringify(body.diagnostics || body.error));
      await page.waitForSelector('#computed');
      assert.equal(await page.locator('.computed-stop').count(), body.route.visits.length);
      const titles = await page.locator('.computed-stop').allTextContents();
      const names = await page.evaluate(ids => ids.map(id => window.SX.studio.place(id).name), body.route.order);
      assert(titles.every((title, i) => title.endsWith(names[i])));
      const content = await page.locator('#computed').innerText();
      assert(content.includes((body.costs.total / 100).toFixed(2)));
      assert(content.includes(body.satisfaction.minimum.toFixed(3)));
      assert(content.includes(body.recommendation_reasons[0]));
      console.log(body.route.order, body.costs.total);
      return payload;
    }
    await page.goto('/platform/team.html');
    await verify();
    await page.goto('/platform/team.html');
    await page.locator('[data-pref="interests"][data-value="历史"]').click();
    await page.fill('#pref-budget', '1000');
    await page.locator('#pref-budget').blur();
    const payload = await verify();
    assert.equal(payload.members[0].weights['历史'], 1);
    assert.equal(payload.constraints.budget, 390000);
    await page.goto('/platform/vote.html');
    await page.click('[data-place="kuanzhai"] [data-vote="must"]');
    assert((await verify()).constraints.required.includes('kuanzhai'));
    assert((await page.locator('#computed').innerText()).includes('宽窄巷子'));
    await page.goto('/platform/team.html');
    await page.fill('[name=end]', '06:00');
    await submit();
    await alert.getByText(/晚于/).waitFor();
    await page.fill('[name=end]', '22:30');
    await page.route('**/api/plan', route => route.continue({postData: '{}'}), {times: 1});
    await submit();
    await alert.getByText(/members/).waitFor();
    await page.route('**/api/plan', route => route.abort(), {times: 1});
    await submit();
    await alert.getByText(/无法连接/).waitFor();
    assert.deepEqual(errors, []);
    console.log('Browser checks passed');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
