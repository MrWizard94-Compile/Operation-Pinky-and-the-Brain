import {readFile,mkdir,mkdtemp} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {resolve,join} from 'node:path'
import {createRequire} from 'node:module'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {build,project,decode} from './project.mjs'

const root=resolve(process.argv[2])
const raw=await readFile(new URL('../../../docs/convergence/results.json',import.meta.url))
const data=JSON.parse(raw)
for(const change of [r=>r.scope='02'+r.scope.slice(2),r=>r.worker=r.worker.slice(0,-4)+'xxxx',
                     r=>r.before='00',r=>r.result='01'+r.result.slice(2)]){
  const row=structuredClone(data.cases[3]);change(row)
  assert.throws(()=>decode(row,3))
}
await assert.rejects(project(root,Buffer.concat([raw,Buffer.from(' ')])))
const out=join(root,'dist/console')
await mkdir(out,{recursive:false})
const digest=await build(root,out)
assert.equal(digest,'9c738648d485d00b44e211b912c4d6140d165fe20fe9017496459bebdf3b8f07')
const {rows}=JSON.parse(await readFile(join(out,'archive.json')))
assert.deepEqual(['Committed','Unresolved','Empty'].map(s=>rows.filter(r=>r.state===s).length),[24,16,8])
if(process.argv.includes('--headless-data'))process.exit(0)
const require=createRequire(join(root,'package.json'))
const {chromium,_electron}=require('playwright')
const {createConsoleServer}=await import(pathToFileURL(join(root,'scripts/serve-console.ts')).href)
const server=createConsoleServer({consoleRoot:out})
await new Promise(done=>server.listen(0,'127.0.0.1',done))
const url='http://127.0.0.1:'+server.address().port
const folder=await mkdtemp(join(tmpdir(),'g1-window-'))
async function verify(page,name){
  const unexpected=[]
  page.on('request',r=>{if(r.method()!=='GET'||new URL(r.url()).pathname.startsWith('/api/'))unexpected.push(r.url())})
  page.on('pageerror',e=>unexpected.push(String(e)))
  await page.waitForSelector('#ui',{timeout:15000})
  for(const r of rows){
    await page.selectOption('#pick',String(r.index))
    assert.equal(await page.textContent('#state'),r.state)
    assert.equal(await page.textContent('#key'),r.key)
    assert.equal(await page.textContent('#seal'),r.receipt??'No committed receipt')
    assert.equal(await page.locator('svg g').count(),r.tasks.length)
    assert.equal(await page.locator('tbody tr').count(),r.steps.length)
    assert.equal(await page.isDisabled('#play'),!r.steps.length)
  }
  await page.selectOption('#pick','9')
  const end=await page.textContent('tbody')
  await page.click('#prev')
  assert.equal(await page.locator('tbody tr').count(),9)
  await page.click('#next')
  await page.click('#play')
  await page.waitForFunction(()=>document.querySelector('#tick').textContent==='10 / 10')
  assert.equal(await page.textContent('tbody'),end)
  await page.locator('svg g').first().click()
  assert.match(await page.textContent('#detail'),/Agent #1 /)
  assert.equal(await page.locator('#refused div').count(),9)
  await page.screenshot({path:name+'.png',fullPage:true})
  await page.route('**/archive.json',route=>route.fulfill({body:'{"version":2}'}))
  await page.reload()
  await page.waitForSelector('#failure:not(:empty)')
  assert.ok(await page.isHidden('#ui'))
  assert.deepEqual(unexpected,[])
  console.log(name,'48 selections, navigation, replay and refusal passed',digest)
}
try{
  const browser=await chromium.launch()
  try{
    const page=await browser.newPage()
    await page.goto(url)
    await verify(page,'chromium')
  }finally{await browser.close()}
  const app=await _electron.launch({cwd:root,executablePath:require('electron'),
    args:['--disable-gpu','--ozone-platform=x11',join(root,'dist/desktop/main.cjs')],
    env:{...process.env,CGP_DESKTOP_USER_DATA:folder,CGP_DESKTOP_DISABLE_GPU:'1'}})
  try{await verify(await app.firstWindow(),'desktop')}finally{await app.close()}
}finally{server.close()}
