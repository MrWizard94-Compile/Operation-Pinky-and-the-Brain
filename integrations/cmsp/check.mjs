import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { launch } from './host.mjs';
const [cmsp,cli]=process.argv.slice(2);
if(!cmsp||!cli)throw Error('Usage: check.mjs <pinned-cmsp-root> <aether-cli>');
const require=createRequire(resolve(cmsp,'package.json'));
const {chromium}=require('playwright');
const lab=await launch({cmsp,cli});
let browser;
try {
  assert.equal(lab.composition.ok,true);
  assert.equal(lab.composition.limitsEnforced,false); // explicitly trusted local backend
  browser=await chromium.launch({headless:true});
  const page=await browser.newPage();
  page.setDefaultTimeout(45000);
  await page.goto(lab.url);
  assert.match(await page.locator('body').innerText(),/CMSP composition/);
  await page.waitForFunction(()=>document.querySelector('#epoch').textContent==='0');
  assert.equal(await page.locator('#diagram [data-node]').count(),5);
  assert.equal(await page.locator('#diagram [data-edge]').count(),4);
  assert.match(await page.locator('#provider').textContent(),/org.wpai.pinky.aether/);
  await page.click('#step');
  await page.waitForFunction(()=>document.querySelector('#epoch').textContent==='1');
  assert.match(await page.locator('#predictions').textContent(),/0\.10000, -0\.10000/);
  // Actual graph report, independent closed-form observation of the p and out nodes.
  assert.equal(await page.locator('tr[data-index="1"] td').nth(4).textContent(),'20000000');
  assert.equal(await page.locator('tr[data-index="3"] td').nth(2).textContent(),'10000000');
  await page.click('#run');
  await page.waitForFunction(()=>Number(document.querySelector('#epoch').textContent)>=2);
  await page.click('#pause');
  await page.waitForFunction(()=>!document.querySelector('#reset').disabled);
  const paused=await page.locator('#epoch').textContent();
  await page.waitForTimeout(450);
  assert.equal(await page.locator('#epoch').textContent(),paused);
  assert.ok(Number(paused)<7,'pause must stop before the fixed cap');
  await page.click('#reset');
  await page.waitForFunction(()=>document.querySelector('#epoch').textContent==='0');
  assert.equal(await page.locator('tr[data-index="1"] td').nth(4).textContent(),'0');
  await page.selectOption('#graph','or');
  await page.waitForFunction(()=>document.querySelectorAll('#nodes tr').length===11);
  assert.equal(await page.locator('#diagram [data-node]').count(),11);
  const before=await page.locator('#nodes').textContent();
  const serverState=()=>page.evaluate(async()=>{
    const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action:'state'})});
    if(!r.ok)throw Error('State request failed');
    return (await r.json()).state;
  });
  const beforeServer=await serverState();
  await page.fill('#value','1000000001');
  await page.click('#edit');
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('bounded parameter'));
  assert.equal(await page.locator('#nodes').textContent(),before);
  // Malformed direct request through the actual CMSP service must not mutate state.
  const bad=await page.evaluate(async()=>{
    const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action:'edit',index:0,value:1})});
    return response.status;
  });
  assert.equal(bad,400);
  assert.equal(await page.locator('#nodes').textContent(),before);
  assert.deepEqual(await serverState(),beforeServer);
  await page.fill('#value','10000000');
  await page.click('#edit');
  await page.waitForFunction(()=>document.querySelector('tr[data-index="2"] td:last-child').textContent==='10000000');
  assert.equal(await page.locator('#epoch').textContent(),'0');
  console.log('PASS CMSP: real compose/callService, Aether activation and parameter view, actual edges, step/run/pause/reset, topology selection, valid edit and two rejected edits');
  console.log('CMSP composition '+lab.composition.fingerprint);
} finally {
  if(browser)await browser.close();
  const report=await lab.close();
  assert.deepEqual(report.diagnostics,[]);
  console.log('CMSP shutdown '+JSON.stringify(report));
}
