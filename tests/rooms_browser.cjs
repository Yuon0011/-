const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try {
    const [a,b]=await Promise.all([1,2].map(()=>browser.newPage({baseURL:process.argv[2]})));
    const errors=[];
    for(const page of [a,b]){
      page.setDefaultTimeout(12000);
      page.on('pageerror',e=>errors.push(e.message));
      await page.goto('/platform/team.html');
    }
    const click=(page,name)=>page.getByRole('button',{name,exact:true}).click();
    const version=(page,v)=>page.waitForFunction(v=>window.SX?.studio?.room?.version>=v,v);
    await click(a,'创建四人房间');
    await version(a,1);
    const code=await a.evaluate(()=>SX.studio.room.code);
    b.once('dialog',d=>d.accept(code));
    await click(b,'加入房间');
    await version(b,2);
    await b.goto('/platform/vote.html');
    assert.equal(await b.inputValue('#voter'),'m2');
    await b.click('[data-place=jinli] [data-vote=like]');
    await click(b,'提交我的偏好和投票');
    await version(b,3);
    await version(a,3);
    for (const n of [3,4]) {
      const peer=await browser.newPage({baseURL:process.argv[2]});
      await peer.goto('/platform/team.html');
      peer.once('dialog',d=>d.accept(code));
      await click(peer,'加入房间');
      await version(peer,n+1);
      assert.equal(await peer.evaluate(()=>SX.studio.room.seat),'m'+n);
    }
    await version(a,5);
    await version(b,5);
    await b.context().setOffline(true);
    await b.click('[data-place=jinli] [data-vote=hold]');
    await click(a,'提交我的偏好和投票');
    await version(a,6);
    await b.context().setOffline(false);
    b.once('dialog',d=>d.accept());
    await click(b,'找回过期草稿');
    await version(b,6);
    assert.equal(await b.evaluate(()=>SX.studio.support('jinli').counts.hold),1);
    await click(b,'提交我的偏好和投票');
    await version(a,7);
    assert.equal(await a.evaluate(()=>SX.studio.support('jinli').counts.hold),1);
    await a.click('#day-form button');
    await a.waitForSelector('#computed .day-editor');
    await a.click('.day-editor summary');
    await a.selectOption('[data-done]','1');
    await a.click('[data-replan]');
    await a.waitForSelector('[data-apply]:visible');
    await a.click('[data-apply]');
    const plan=page=>page.evaluate(()=>JSON.parse(sessionStorage.getItem('planning.singleDay.v1')));
    await a.waitForFunction(()=>JSON.parse(sessionStorage.getItem('planning.singleDay.v1'))?.progress);
    await a.waitForLoadState();
    await click(a,'发布当前路线');
    await version(b,8);
    const result=await plan(b);
    assert.deepEqual(result.route.order,(await plan(a)).route.order);
    assert.deepEqual(result.progress.completed,result.route.order.slice(0,1));
    await click(b,'查看路线');
    await b.waitForSelector('#computed .day-editor');
    assert.deepEqual(errors,[]);
    console.log('four-context vote, progress, publish and sync passed');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
