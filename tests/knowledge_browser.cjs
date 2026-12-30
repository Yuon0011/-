const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 const p=await b.newPage();
 p.setDefaultTimeout(8000);
 await p.goto(process.argv[2]+'/platform/knowledge.html');
 await p.waitForSelector('svg text');
 await p.waitForSelector('meter');
 await p.selectOption('select:first-child','hz_west');
 await p.waitForSelector('#hits p:has-text("hz_west")');
 assert.equal(await p.locator('meter').count(),5);
 console.log(await p.locator('#hits p').first().innerText());
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
