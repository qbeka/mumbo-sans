// The rewriting is done by the font. This file types the demo, lifts the words that count, and makes finished sentences real.
import { reader, rewrite, sentences, bare, mine } from './read.mjs'
const $ = (id) => document.getElementById(id), box = $('say'), raw = $('raw'), copy = $('copy'), glow = $('glow')
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const wait = (ms) => new Promise((r) => setTimeout(r, ms))
let say, ev, demos = []

// after a swap the grey line still shows what was typed
let was = { real: '', typed: '' }
const typed = () => (was.real && box.value.startsWith(was.real) ? was.typed + box.value.slice(was.real.length) : box.value)
const clauses = (t) => t.split(/(?<=[.!?;])(?=\s)/)
const memo = new Map()
function term(clause) {
  const c = clause.trim().replace(/[.!?;]+$/, '')
  if (!say || !c) return
  if (!memo.has(c)) memo.set(c, ev.say.indexOf(say(c + '.').text))
  return memo.get(c)
}
// a longer message gets smaller type instead of scrolling out of sight
const fit = () => { const n = box.value.length; box.parentNode.style.setProperty('--fit', n < 100 ? 1 : n < 220 ? 0.68 : 0.46) }
function draw() {
  fit()
  let n = 0
  const put = (t, q) => {
    const s = raw.children[n] ?? raw.appendChild(document.createElement('span')); n++
    if (s.textContent !== t) s.textContent = t
    s.className = q ? 'on' : ''; s.style.setProperty('--q', q)
  }
  for (const c of clauses(typed())) {
    const k = term(c)
    for (const b of c.split(/(\s+)/)) if (b) put(b, k >= 0 ? ev.words[b.toLowerCase().replace(/[^a-z']/g, '')]?.[k] ?? 0 : 0)
  }
  while (raw.children.length > n) raw.lastChild.remove()
}

const kept = new Set() // sentences someone took back
// a short wash of colour behind a sentence that just changed
let shown = ''
function flash() {
  if (!say || !/[.!?]\s?$/.test(box.value)) return
  const out = rewrite(say, box.value, kept).text, old = shown; shown = out
  if (still || out === box.value && !was.real) return
  const fresh = out.match(/[^.!?]+[.!?]+/g)?.map((x) => x.trim()).filter((x) => ev.say.includes(x) && !old.includes(x)) ?? []
  if (!fresh.length) return
  const x = fresh.at(-1), i = out.lastIndexOf(x), m = document.createElement('mark'); m.textContent = x
  glow.replaceChildren(out.slice(0, i), m); glow.scrollTop = box.scrollTop
}

let run = 0, at = 0
async function play(text) {
  const me = ++run; box.classList.add('live'); kept.clear(); was = { real: '', typed: '' }; shown = ''; glow.replaceChildren(); box.value = ''; draw()
  if (still) { box.value = text; return draw() }
  for (const ch of text) {
    if (me !== run) return
    if (/[.!?]/.test(ch)) await wait(420)
    if (me !== run) return
    box.value += ch; draw(); flash(); await wait(/[.!?]/.test(ch) ? 900 : ch === ' ' ? 50 : 20 + Math.random() * 34)
  }
}
async function loop() { for (;;) { const me = run + 1; await play(demos[at++ % demos.length]); await wait(3200); if (run !== me || still) return } }

// a finished sentence becomes real text. execCommand keeps the browser's own undo.
let swapped = null
// the font only has to work when a sentence ends, so typing stays instant however long the message is
const live = (t) => box.classList.toggle('live', /[.!?]$/.test(t) && !sentences(t).some((s) => mine(s, kept)))
const keep = (t) => sentences(t).forEach((s) => s.trim() && kept.add(bare(s)))
let writing = false, size = 0
const write = (t) => { writing = true; box.select(); document.execCommand('insertText', false, t); writing = false; size = t.length }
let rest
function finish() {
  clearTimeout(rest); const t = box.value
  if (!say || !t.trim() || box.selectionStart !== t.length) return false
  const r = rewrite(say, /[.!?]\s*$/.test(t) ? t : t.trimEnd() + '.', kept)
  if (!r.changed || r.text === t.trimEnd() + '.') return false
  const real = r.text.trimEnd() + ' ', back = { real, text: t, was }
  was = { real, typed: typed().trimEnd() + ' ' }; write(real); swapped = back; draw(); flash(); return true
}
box.addEventListener('input', (e) => {
  run++; const t = box.value
  if (!t) kept.clear()
  if (!writing && t.length < size) glow.replaceChildren()
  size = t.length
  if (e.inputType === 'historyUndo') {
    keep(t)
    // undo leaves the restored text selected, and the next letter would wipe it
    const end = () => box.selectionStart !== box.selectionEnd && box.setSelectionRange(box.value.length, box.value.length)
    end(); setTimeout(end)
  }
  live(t)
  if (swapped && t !== swapped.real) swapped = null
  clearTimeout(rest)
  if (!writing && !e.isComposing && !e.inputType?.startsWith('history') && !e.inputType?.startsWith('delete')) {
    if (/[.!?]\s$/.test(t)) finish()
    else rest = setTimeout(finish, 1100) // stopping for a moment ends the sentence too
  }
  draw(); flash()
})
box.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); finish() } })
box.addEventListener('keydown', (e) => {
  // backspace right after a swap gives your words back, the way phone autocorrect does
  if (e.key !== 'Backspace' || !swapped || box.value !== swapped.real || box.selectionStart !== box.value.length) return
  e.preventDefault(); const s = swapped; swapped = null; was = s.was; keep(s.text); glow.replaceChildren(); write(s.text.replace(/[.!?]?\s*$/, ''))
})
box.addEventListener('pointerdown', () => { if (!swapped && demos.includes(box.value)) box.select(); run++ })
glow.addEventListener('animationend', () => glow.replaceChildren())
box.addEventListener('scroll', () => { glow.scrollTop = box.scrollTop })
$('next').onclick = () => play(demos[at++ % demos.length])
copy.onclick = async () => {
  if (!say) return
  const t = box.value.trimEnd()
  const end = /[.!?]$/.test(t) ? '' : '.', r = rewrite(say, t + end, kept)
  await navigator.clipboard.writeText(r.changed ? r.text : t); copy.textContent = 'Copied'; setTimeout(() => (copy.textContent = 'Copy'), 1400)
}

const [hb, bytes, data] = await Promise.all([import('./hb/index.mjs'), fetch('MumboSans-Regular.ttf').then((r) => r.arrayBuffer()), fetch('evidence.json').then((r) => r.json()), document.fonts.load('40px "Mumbo Sans"')])
say = reader(hb, bytes); ev = data; demos = data.demos
if (!box.value) loop(); else draw()
