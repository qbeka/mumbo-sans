(() => {
  if (window.__mumbo) return window.__mumbo()
  const css = document.createElement('style')
  css.textContent = `@font-face{font-family:"Mumbo Sans";src:url("${chrome.runtime.getURL('MumboSans-Regular.woff2')}")}
  .mumbo-on textarea,.mumbo-on [contenteditable],.mumbo-on [contenteditable] *{font-family:"Mumbo Sans",sans-serif!important;font-feature-settings:"calt" 0!important;letter-spacing:normal!important}
  .mumbo-on.mumbo-live textarea,.mumbo-on.mumbo-live [contenteditable],.mumbo-on.mumbo-live [contenteditable] *{font-feature-settings:"calt" 1!important}`
  document.head.append(css)
  const frame = document.createElement('iframe'); frame.src = chrome.runtime.getURL('frame.html'); frame.style.display = 'none'
  const { port1, port2 } = new MessageChannel(), waiting = new Map(); let n = 0
  port1.onmessage = (e) => { waiting.get(e.data.id)?.(e.data); waiting.delete(e.data.id) }
  addEventListener('message', function go(e) { if (e.source === frame.contentWindow && e.data === 'mumbo-ready') { removeEventListener('message', go); frame.contentWindow.postMessage('port', new URL(frame.src).origin, [port2]) } })
  document.documentElement.append(frame)
  const ask = (text, kept) => new Promise((r) => { waiting.set(++n, r); port1.postMessage({ id: n, text, kept: [...kept] }) })
  const root = document.documentElement, field = (el) => el?.closest?.('textarea,[contenteditable]:not([contenteditable="false"])')
  // the piece of text being typed: the whole textarea, or the paragraph text around the caret
  const spot = (el) => {
    if (el.tagName === 'TEXTAREA') return { text: el.value, atEnd: el.selectionStart === el.value.length, pick: () => el.select() }
    const sel = getSelection(), n = sel.focusNode
    if (n?.nodeType !== 3 || !el.contains(n)) return null
    return { text: n.data, atEnd: sel.isCollapsed && sel.focusOffset === n.length, pick: () => sel.setBaseAndExtent(n, 0, n, n.length) }
  }
  const plain = (t) => t.replaceAll('\u00a0', ' '), kept = new WeakMap(), keptIn = (el) => kept.get(el) ?? kept.set(el, new Set()).get(el)
  const pieces = (t) => t.split(/(?<=[.!?])(?=\s)/).map((s) => s.trim().replace(/[.!?]+$/, '')).filter(Boolean)
  const keep = (el, t) => pieces(t).forEach((s) => keptIn(el).add(s)) // sentences someone took back stay theirs
  let last = { text: '', out: null }, busy = false, undo = null
  const swap = (el, at, out) => {
    busy = true; at.pick(); document.execCommand('insertText', false, out + at.text.match(/\s*$/)[0]); busy = false, undo = null
    // moving the cursor closes the undo step, so what you type next is undone separately
    const sel = getSelection(), n = sel.focusNode, o = sel.focusOffset
    if (n?.nodeType === 3 && o) { sel.collapse(n, 0); sel.collapse(n, o) }
    last = { text: '', out: null }; undo = { el, text: at.text, real: plain(out + at.text.match(/\s*$/)[0]) }
  }
  addEventListener('input', async (e) => {
    const el = field(e.target); if (busy || !el || !root.classList.contains('mumbo-on')) return
    const at = spot(el); if (!at) { if (!(el.value ?? el.textContent).trim()) keptIn(el).clear(); return }
    if (!plain(at.text).trim()) keptIn(el).clear()
    if (e.inputType === 'historyUndo') {
      keep(el, plain(at.text))
      // undo leaves the restored text selected, and the next letter would wipe it
      const end = () => { if (el.tagName === 'TEXTAREA') { if (el.selectionStart !== el.selectionEnd) el.setSelectionRange(el.value.length, el.value.length) } else if (!getSelection().isCollapsed) getSelection().collapseToEnd() }
      end(); setTimeout(end)
    }
    // the font only has to work when a sentence ends, so typing stays instant however long the message is
    root.classList.toggle('mumbo-live', /[.!?]$/.test(plain(at.text)) && !pieces(plain(at.text)).some((s) => keptIn(el).has(s)))
    if (undo && undo.real !== plain(at.text)) undo = null
    const t = plain(at.text), done = /[.!?]\s*$/.test(t), r = await ask(done ? t : t + '.', keptIn(el)), now = spot(el)
    if (!now || plain(now.text) !== t) return
    last = { text: t, out: r.changed ? r.text.trimEnd() : null }
    // a finished sentence becomes real text on its own
    if (last.out && now.atEnd && /[.!?]\s$/.test(t) && !e.inputType?.startsWith('history') && !e.isComposing) swap(el, now, last.out)
  }, true)
  addEventListener('keydown', (e) => {
    // backspace right after a swap gives your words back, the way phone autocorrect does
    if (e.key !== 'Backspace' || !undo || undo.el !== field(e.target)) return
    const at = spot(undo.el); if (!at?.atEnd || plain(at.text) !== undo.real) return
    e.preventDefault(); e.stopImmediatePropagation(); const { el, text: back } = undo; undo = null; keep(el, plain(back))
    busy = true; at.pick(); document.execCommand('insertText', false, back.replace(/[.!?]?\s*$/, '')); busy = false
  }, true)
  addEventListener('keydown', (e) => {
    // Enter usually sends, so the last sentence has to be real before the page sees the key
    const el = field(e.target); if (e.key !== 'Enter' || e.isComposing || !el || !root.classList.contains('mumbo-on')) return
    const at = spot(el); if (at?.atEnd && last.out && last.text === plain(at.text)) swap(el, at, last.out)
  }, true)
  window.__mumbo = () => root.classList.toggle('mumbo-on')
  window.__mumbo()
})()
