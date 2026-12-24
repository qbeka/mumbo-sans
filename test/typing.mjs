// Type with real key events in headless Chrome and screenshot: does the font keep up while typing?
import { spawn } from 'node:child_process'; import { writeFileSync, mkdtempSync, copyFileSync } from 'node:fs'; import { createServer } from 'node:http'; import { readFileSync } from 'node:fs'; import { tmpdir } from 'node:os'
const PORT = +(process.env.PORT ?? 8941)
const [, , font, out, css = '', ...t] = process.argv, text = t.join(' '), dir = mkdtempSync(tmpdir() + '/m')
const html = `<!doctype html><meta charset=utf-8><style>@font-face{font-family:M;src:url(/f)}textarea{font:44px/1.2 M;width:1100px;height:330px;letter-spacing:normal;${css}}</style><textarea id=a autofocus></textarea><div id=e contenteditable style="font:44px M;width:1100px;height:120px;border:1px solid"></div>`
const srv = createServer((q, r) => { q.url === '/f' ? r.end(readFileSync(font)) : (r.setHeader('content-type', 'text/html'), r.end(html)) }).listen(PORT)
const ch = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${PORT + 400}`, `--user-data-dir=${dir}`, '--window-size=1160,640', `http://localhost:${PORT}/`], { stdio: 'ignore' })
let tab; for (let i = 0; i < 60 && !tab; i++) { await new Promise((r) => setTimeout(r, 200)); tab = await fetch(`http://localhost:${PORT + 400}/json`).then((r) => r.json()).then((l) => l.find((x) => x.type === 'page')).catch(() => 0) }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let id = 0; const w = new Map(); ws.onmessage = (e) => { const m = JSON.parse(e.data); w.get(m.id)?.(m.result) }
const send = (method, params = {}) => new Promise((r) => { w.set(++id, r); ws.send(JSON.stringify({ id, method, params })) })
const ev = (x) => send('Runtime.evaluate', { expression: x, awaitPromise: true })
await ev("document.fonts.load('44px M')")
for (const el of ['a', 'e']) { await ev(`${el}.focus()`); for (const c of text) { await send('Input.dispatchKeyEvent', { type: 'char', text: c }); await ev('new Promise(r=>requestAnimationFrame(r))') } }
writeFileSync(out, Buffer.from((await send('Page.captureScreenshot')).data, 'base64')); ch.kill(); srv.close(); ws.close(); process.exit(0)
