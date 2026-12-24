import uharfbuzz as hb, re
class Shaper:
    def __init__(s, path):
        s.face = hb.Face(hb.Blob.from_file_path(path)); s.font = hb.Font(s.face)
        from fontTools.ttLib import TTFont
        t = TTFont(path); s.order = t.getGlyphOrder()
        s.rev = {}
        for c, g in t.getBestCmap().items(): s.rev.setdefault(g, chr(c) if c != 0x200B else '')
        s.hit = None
    def glyphs(s, text, on=True):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(s.font, b, {'calt': on})
        return [s.order[i.codepoint] for i in b.glyph_infos]
    def read(s, text):
        o = ''
        for g in s.glyphs(text):
            if g.startswith('say.'): o += chr(int(g[4:], 16))
            elif g.startswith('hid'): pass
            else: o += s.rev.get(g, '<' + g + '>')
        return o
