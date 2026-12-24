// Load the extension in headless Chrome, switch it on, type a ramble, press Tab, read the real text back.
import { spawn } from 'node:child_process'; import { mkdtempSync, writeFileSync } from 'node:fs'; import { createServer } from 'node:http'; import { tmpdir } from 'node:os'
const root = new URL('../extension', import.meta.url).pathname, dir = mkdtempSync(tmpdir() + '/m'), sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const html = `<!doctype html><meta charset=utf-8><textarea id=a style="font:30px sans-serif;width:900px;height:120px"></textarea><div id=e contenteditable style="font:30px serif;width:900px;border:1px solid"><p><br></p></div>`
const srv = createServer((q, r) => { r.setHeader('content-type', 'text/html'); if (q.url === '/strict') r.setHeader('content-security-policy', "default-src 'self'; style-src 'self' 'unsafe-inline'"); r.end(html) }).listen(8942)
const ch = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--remote-debugging-pipe', '--enable-unsafe-extension-debugging', `--user-data-dir=${dir}`, '--window-size=1000,500', 'about:blank'], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] })
let id = 0, buf = ''; const w = new Map(); ch.stdio[4].on('data', (d) => { buf += d; let i; while ((i = buf.indexOf('\0')) >= 0) { const m = JSON.parse(buf.slice(0, i)); buf = buf.slice(i + 1); if (m.id) { w.get(m.id)?.(m); w.delete(m.id) } } })
const send = (method, params = {}, sessionId) => new Promise((r) => { w.set(++id, (m) => { if (m.error) console.log('ERR', method, m.error.message); r(m.result) }); ch.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + '\0') })
const ext = await send('Extensions.loadUnpacked', { path: root }); console.log('extension', !!ext?.id)
for (const path of ['/', '/strict']) {
  const { targetId } = await send('Target.createTarget', { url: 'http://localhost:8942' + path }); await sleep(900)
  const { sessionId: s } = await send('Target.attachToTarget', { targetId, flatten: true }); const ev = async (x) => (await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }, s))?.result?.value
  // same call the toolbar button makes
  const sw = (await send('Target.getTargets', {})).targetInfos.find((t) => t.type === 'service_worker' && t.url.includes(ext.id)); const { sessionId: b } = await send('Target.attachToTarget', { targetId: sw.targetId, flatten: true })
  const r = await send('Runtime.evaluate', { awaitPromise: true, returnByValue: true, expression: `(async()=>{const [t]=(await chrome.tabs.query({})).slice(-1);try{await chrome.scripting.executeScript({target:{tabId:t.id},files:['page.js']});return 'on'}catch(e){return String(e)}})()` }, b)
  console.log(path, 'inject:', r.result.value); await sleep(2500)
  for (const el of ['a', 'e']) {
    const type = async (t) => { for (const c of t) { await send('Input.dispatchKeyEvent', { type: 'char', text: c }, s); await sleep(4) } await sleep(200) }
    const real = () => ev(`JSON.stringify(${el}.value??${el}.innerText)`)
    await ev(`${el}.focus()`); await sleep(300); await type('it charged me twice when i clicked pay twice. '); console.log(' ', el, 'sentence done:', await real())
    for (const type of ['rawKeyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: 'Backspace', code: 'Backspace', windowsVirtualKeyCode: 8 }, s)
    await sleep(200); console.log(' ', el, 'backspace:    ', await real()); await type('. ')
    console.log(' ', el, 'typed . again:', await real())
    await type('fix the login page. when i hit a guy it should freeze for a tiny bit so it feels heavy'); console.log(' ', el, 'still typing: ', await real())
    await ev(`window.sent='';${el}.onkeydown=k=>{if(k.key==='Enter'){k.preventDefault();window.sent=${el}.value??${el}.innerText}}`)
    await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 }, s); await sleep(200)
    console.log(' ', el, 'page received:', await ev('JSON.stringify(sent)')); await ev("document.execCommand('undo')"); await sleep(200); console.log(' ', el, 'after undo:   ', await real()); await type(' ok'); console.log(' ', el, 'typed on:     ', await real())
  }
}
ch.kill(); srv.close(); process.exit(0)
