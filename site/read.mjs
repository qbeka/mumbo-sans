// Shape text with the font, then read the glyphs back as text.
// There is no model here. HarfBuzz runs the font and the font does the rest.
export function reader(hb, bytes) {
  const face = new hb.Face(new hb.Blob(bytes)), font = new hb.Font(face), back = new Map()
  for (const u of face.collectUnicodes()) {
    const g = font.nominalGlyph(u)
    if (!back.has(g)) back.set(g, u === 0x200b ? '' : String.fromCodePoint(u))
  }
  const line = (text) => {
    if (!text) return { text: '', changed: false }
    const b = new hb.Buffer(); b.addText(text); b.guessSegmentProperties(); hb.shape(font, b)
    let out = ''
    for (const { codepoint: g, cluster } of b.getGlyphInfos()) {
      out += g === 0 ? String.fromCodePoint(text.codePointAt(cluster)) : back.get(g) ?? ''
    }
    const changed = out !== text
    return { text: changed ? out.trim() : text, changed }
  }
  return (text) => { const r = text.split('\n').map(line); return { text: r.map((x) => x.text).join('\n'), changed: r.some((x) => x.changed) } }
}

// Rewrite a whole message one sentence at a time, leaving alone the sentences someone took back.
export const sentences = (t) => t.split(/(?<=[.!?])(?=\s)/)
export const bare = (s) => s.trim().replace(/[.!?]+$/, '')
// yours if you took it back, also when you carry on writing it
export const mine = (s, kept) => [...kept].some((k) => bare(s) === k || bare(s).startsWith(k + ' '))
export function rewrite(say, text, kept = new Set()) {
  const out = sentences(text).map((s) => (!s.trim() || mine(s, kept) ? s : s.match(/^\s*/)[0] + say(s.trim()).text + s.match(/\s*$/)[0])).join('')
  return { text: out, changed: out !== text }
}
