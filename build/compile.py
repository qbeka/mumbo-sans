"""Compile a trained word-evidence model into OpenType GSUB tables.

usage: compile.py model.json out.ttf

model.json: {"T":int, "bias":[int per term], "blockers":[words],
             "terms":[{"term","say"}], "words":{word:[[term_index, weight]...]}}
"""
import sys, json, glob, os, itertools, string
from collections import defaultdict
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.otlLib import builder as ob

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = glob.glob(HERE + '/../fonts-src/InstrumentSans*.ttf')[0]
LOW = string.ascii_lowercase
IGN_BASE = 0x0002 | 0x0004            # ignore bases and ligatures
USE_SET = 0x0010                      # use mark filtering set


def compile_font(model, out, family='Mumbo Sans'):
    f = instantiateVariableFont(TTFont(SRC), {'wght': 400, 'wdth': 100})
    bold = instantiateVariableFont(TTFont(SRC), {'wght': 640, 'wdth': 100})
    for t in ('GSUB', 'GPOS', 'GDEF', 'STAT', 'DSIG', 'HVAR', 'MVAR', 'avar', 'gasp', 'prep', 'fpgm', 'cvt '):
        if t in f: del f[t]
    cmap, bcmap = f.getBestCmap(), bold.getBestCmap()
    glyf, hmtx = f['glyf'], f['hmtx']
    order = list(f.getGlyphOrder())
    empty = TTGlyphPen(None).glyph()

    def add(name, glyph=None, adv=0, lsb=0):
        order.append(name)
        glyf.glyphs[name] = glyph if glyph is not None else empty
        hmtx.metrics[name] = (adv, lsb)
        return name

    def copy(src_font, src, name):
        gs = src_font.getGlyphSet(); p = TTGlyphPen(None)
        d = DecomposingRecordingPen(gs); gs[src].draw(d); d.replay(p)
        g = p.glyph(); adv = src_font['hmtx'][src][0]
        g.recalcBounds(src_font['glyf'])
        return add(name, g, adv, getattr(g, 'xMin', 0) or 0)

    L = {c: cmap[ord(c)] for c in LOW}
    U = {c: cmap[ord(c.upper())] for c in LOW}
    AP = [cmap[0x27], cmap[0x2019]]
    letters = list(L.values()) + list(U.values()) + AP

    # working glyphs (never drawn at rest)
    ini, fin, one, up = ({c: add(f'{c}.{s}', None) for c in LOW} for s in ('ini', 'fin', 'one', 'up'))
    Ui, = ({c: add(f'{c.upper()}.ini', None) for c in LOW},)
    BND, CAP1, CAPA, DEAD = (add(n) for n in ('m.bnd', 'm.cap', 'm.caps', 'm.dead'))
    HID = add('hid'); add('hid.keep'); add('sp.keep')
    SLO, SHI, T = -40, 160, model['T']
    S = {v: add(f'sum.{v + 40}') for v in range(SLO, SHI + 1)}      # a running total
    V = {v: add(f'val.{v}') for v in range(T, 161)}                 # a finished total, once it counts
    X, OUT = add('m.lost'), add('m.out')
    hits = [add(f'hit{i}') for i in range(len(model['terms']))]
    pairs = [w for w in model['words'] if ' ' in w]
    words = sorted({w for w in model['words'] if ' ' not in w} | set(model['blockers']) | {x for p in pairs for x in p.split()})
    words = [w for w in words if len(w) > 1 and all(c in LOW + "'" for c in w) and w[0] != "'" and w[-1] != "'"]
    W = {w: add('word.' + w.replace("'", '_')) for w in words}

    Wc = {w: add('curly.' + w.replace("'", '_')) for w in words if "'" in w}   # typed with a curly apostrophe
    PW = {p: add('pair.' + p.replace(' ', '_').replace("'", '-')) for p in pairs if all(x in W for x in p.split())}

    # semibold alphabet for the words the font writes itself
    said = sorted(set(''.join(t['say'] for t in model['terms'])))
    B = {c: copy(bold, bcmap[ord(c)], f'say.{ord(c):04x}') for c in said}
    SP = B.get(' ') or copy(bold, bcmap[32], 'say.0020')

    # a hidden letter reads as a zero-width space, so PDFs do not fall back to the typed text
    for t in f['cmap'].tables:
        if t.isUnicode(): t.cmap[0x200B] = 'hid.keep'
    f.setGlyphOrder(order); glyf.glyphOrder = order
    glyf._reverseGlyphOrder = {}
    gid = {n: i for i, n in enumerate(order)}
    f['maxp'].numGlyphs = len(order)

    allW = list(W.values()) + list(Wc.values()) + list(PW.values())
    marks = allW + hits + [BND, CAP1, CAPA, DEAD, X, OUT] + list(S.values()) + list(V.values())
    sets, setidx = [], {}

    def mset(glyphs):
        k = tuple(sorted(set(glyphs), key=gid.get))
        if k not in setidx: setidx[k] = len(sets); sets.append(k)
        return setidx[k]

    lookups, main = [], []

    def cov(gl):
        c = ot.Coverage(); c.glyphs = sorted(set(gl), key=gid.get); return c

    def lookup(typ, subs, flag=0, fset=None, top=True):
        lk = ot.Lookup(); lk.LookupType = typ
        lk.LookupFlag = flag | (USE_SET if fset is not None else 0)
        if fset is not None: lk.MarkFilteringSet = fset
        lk.SubTable = subs; lk.SubTableCount = len(subs)
        lookups.append(lk); i = len(lookups) - 1
        if top: main.append(i)
        return i

    def single(m, **k):
        items = sorted(m.items(), key=lambda x: gid[x[0]]); subs = []
        for i in range(0, len(items), 20000): s = ot.SingleSubst(); s.mapping = dict(items[i:i + 20000]); subs.append(s)   # one table holds 32k at most
        return lookup(1, subs, **k)

    def multiple(m, chunk=2500, **k):
        items = sorted(m.items(), key=lambda x: gid[x[0]]); subs = []
        for i in range(0, len(items), chunk):
            s = ot.MultipleSubst(); s.mapping = {a: list(b) for a, b in items[i:i + chunk]}; subs.append(s)
        return lookup(2, subs, **k)

    def chain(rules, **k):
        """format 3 rules: (backtrack, input, lookahead, nested lookup index or None)"""
        subs = []
        for b, inp, a, act in rules:
            s = ot.ChainContextSubst(); s.Format = 3
            s.BacktrackCoverage = [cov(x) for x in reversed(b)]; s.BacktrackGlyphCount = len(b)
            s.InputCoverage = [cov(x) for x in inp]; s.InputGlyphCount = len(inp)
            s.LookAheadCoverage = [cov(x) for x in a]; s.LookAheadGlyphCount = len(a)
            s.SubstLookupRecord = []
            if act is not None:
                r = ot.SubstLookupRecord(); r.SequenceIndex = 0; r.LookupListIndex = act
                s.SubstLookupRecord = [r]
            s.SubstCount = len(s.SubstLookupRecord); subs.append(s)
        return lookup(6, subs, **k)

    def reverse(m, ahead, **k):
        items = sorted(m, key=gid.get); subs = []
        for i in range(0, len(items), 20000):
            s = ot.ReverseChainSingleSubst(); s.Format = 1
            c = cov(items[i:i + 20000]); s.Coverage = c; s.Substitute = [m[g] for g in c.glyphs]; s.GlyphCount = len(c.glyphs)
            s.BacktrackCoverage = []; s.BacktrackGlyphCount = 0
            s.LookAheadCoverage = [cov(ahead)]; s.LookAheadGlyphCount = 1; subs.append(s)
        return lookup(8, subs, **k)

    # ---- 1. find word edges, fold case ------------------------------------
    lc, uc = list(L.values()), list(U.values())
    toini = single({**{L[c]: ini[c] for c in LOW}, **{U[c]: Ui[c] for c in LOW}}, top=False)
    alli = list(ini.values()) + list(Ui.values())
    digits = [cmap[ord(c)] for c in '0123456789']
    chain([([letters + alli + digits], [lc + uc], [], None), ([], [lc + uc], [], toini)])
    capall = multiple({Ui[c]: [CAPA, ini[c]] for c in LOW}, top=False)
    cap1 = multiple({Ui[c]: [CAP1, ini[c]] for c in LOW}, top=False)
    chain([([], [list(Ui.values())], [uc, uc], capall),
           ([], [list(Ui.values())], [uc, [g for g in order if g not in set(letters)][:0] or [cmap[32]]], capall),
           ([], [list(Ui.values())], [], cap1)])
    toup = single({U[c]: up[c] for c in LOW}, top=False)
    chain([([[CAPA], list(ini.values())], [uc], [], toup), ([list(up.values())], [uc], [], toup)])
    single({up[c]: L[c] for c in LOW})
    tofin = single({**{L[c]: fin[c] for c in LOW}, **{ini[c]: one[c] for c in LOW}}, top=False)
    chain([([], [lc + list(ini.values())], [letters + digits], None),
           ([], [lc + list(ini.values())], [], tofin)])

    # ---- 2. whole words become one glyph ----------------------------------
    by = defaultdict(list)
    for w in words:
        for ap in (AP if "'" in w else AP[:1]):
            seq = [ini[w[0]]] + [ap if c == "'" else L[c] for c in w[1:-1]] + [fin[w[-1]]]
            by[seq[0]].append((seq[1:], Wc[w] if ap != AP[0] else W[w]))
    subs = []
    for first in sorted(by, key=gid.get):
        s = ot.LigatureSubst(); ls = []
        for comp, g in sorted(by[first], key=lambda x: (-len(x[0]), x[1])):
            l = ot.Ligature(); l.Component = comp; l.CompCount = len(comp) + 1; l.LigGlyph = g; ls.append(l)
        s.ligatures = {first: ls}; subs.append(s)
    lookup(4, subs)

    # ---- 3. clause boundaries ---------------------------------------------
    ends = [cmap[ord(c)] for c in '.!?;']
    bnd = multiple({g: [g, BND] for g in ends}, top=False)
    chain([([], [ends], [ends + [c for c in letters + digits + allW + list(ini.values()) + [CAP1, CAPA]]], None), ([], [ends], [], bnd)])
    bl = [W[w] for w in model['blockers'] if w in W]
    if bl: multiple({g: [BND, g] for g in bl})

    # word pairs leave one extra piece of evidence between them. Like the training, a pair reaches over
    # commas, digits and one-letter words ("what i mean"), but never over a word the font does not know.
    if PW:
        multiple({ini[c]: [ini[c], DEAD] for c in LOW})
        rs = defaultdict(list); ins = {}
        for p, g in PW.items():
            x, y = p.split()
            # insertion lookups are shared: one per slot, each first word uses each slot once
            slot = len(rs[W[x]]); ins.setdefault(slot, {})[W[x]] = [W[x], g]
            rs[W[x]].append((W[y], slot))
        at = {slot: multiple(m, top=False) for slot, m in ins.items()}
        firsts, subs, part, size = sorted(rs, key=gid.get), [], [], 0
        def flush():
            s = ot.ChainContextSubst(); s.Format = 1; s.Coverage = cov(part); s.ChainSubRuleSet = []
            for w1 in s.Coverage.glyphs:
                st = ot.ChainSubRuleSet(); st.ChainSubRule = []
                for w2, slot in rs[w1]:
                    r = ot.ChainSubRule(); r.Backtrack = []; r.BacktrackGlyphCount = 0; r.Input = []; r.InputGlyphCount = 1
                    r.LookAhead = [w2]; r.LookAheadGlyphCount = 1
                    q = ot.SubstLookupRecord(); q.SequenceIndex = 0; q.LookupListIndex = at[slot]; r.SubstLookupRecord = [q]; r.SubstCount = 1
                    st.ChainSubRule.append(r)
                st.ChainSubRuleCount = len(st.ChainSubRule); s.ChainSubRuleSet.append(st)
            s.ChainSubRuleSetCount = len(s.ChainSubRuleSet); subs.append(s)
        for w1 in firsts:
            if part and size + len(rs[w1]) > 1500: flush(); part, size = [], 0
            part.append(w1); size += len(rs[w1])
        if part: flush()
        lookup(6, subs, flag=IGN_BASE, fset=mset(list(W.values()) + list(Wc.values()) + [DEAD, BND]))
        if model.get('vague'):   # every word the small brain does not know leaves a mark that counts against it
            known = set(model['vague'])
            multiple({**{W[w]: [W[w], OUT] for w in words if w not in known}, **{Wc[w]: [Wc[w], OUT] for w in Wc if w not in known}, DEAD: [OUT]})
        else: multiple({DEAD: []})

    # Browsers reshape only from the last "safe" spot while you type. This rule changes nothing, but
    # because it always matches, every clause is marked unsafe to split and is always read whole.
    # The space between two sentences is swapped out first, which leaves one safe spot at each sentence start,
    # so a long message does not get slower and slower to type.
    SPK = 'sp.keep'; space = cmap[32]
    keepsp = single({space: SPK}, top=False)
    chain([([[BND]], [[space]], [], keepsp), ([], [[space]], [[BND]], keepsp)])
    everything = [g for g in order if g not in (BND, SPK, '.notdef')]
    chain([([everything], [everything], [], None)])

    # ---- 4. the neurons ---------------------------------------------------
    ev = defaultdict(dict)
    for w, row in model['words'].items():
        g = W.get(w) or PW.get(w)
        if g:
            for k, q in row:
                ev[k][g] = q
                if w in Wc: ev[k][Wc[w]] = q
    for k, q in model.get('out', []):
        if q: ev[k][OUT] = q
    allS, allV = list(S.values()), list(V.values())
    bias = model.get('bias') or [0] * len(hits)
    clamp = lambda v: max(SLO, min(SHI, v))
    plus = {a: single({S[b]: S[clamp(a + b)] for b in S}, top=False) for a in S}
    gone = multiple({g: [] for g in allS}, top=False)
    sset, vset = mset(allS + [BND]), mset(allV + [BND])

    def running_total():
        """each total takes the one before it and adds itself, left to right"""
        s = ot.ChainContextSubst(); s.Format = 2; s.Coverage = cov(allS); s.LookAheadClassDef = ot.ClassDef(); s.LookAheadClassDef.classDefs = {}
        s.BacktrackClassDef = ot.ClassDef(); s.BacktrackClassDef.classDefs = {S[a]: i + 1 for i, a in enumerate(S)}
        s.InputClassDef = ot.ClassDef(); s.InputClassDef.classDefs = {g: 1 for g in allS}
        st = ot.ChainSubClassSet(); st.ChainSubClassRule = []
        for i, a in enumerate(S):
            r = ot.ChainSubClassRule(); r.Backtrack = [i + 1]; r.BacktrackGlyphCount = 1; r.Input = []; r.InputGlyphCount = 1; r.LookAhead = []; r.LookAheadGlyphCount = 0
            q = ot.SubstLookupRecord(); q.SequenceIndex = 0; q.LookupListIndex = plus[a]; r.SubstLookupRecord = [q]; r.SubstCount = 1; st.ChainSubClassRule.append(r)
        st.ChainSubClassRuleCount = len(st.ChainSubClassRule); s.ChainSubClassSet = [None, st]; s.ChainSubClassSetCount = 2
        return s

    nr = 0
    for k in sorted(ev):
        multiple({g: [g, S[clamp(q)]] for g, q in ev[k].items()}); nr += len(ev[k])
        lookup(6, [running_total()], flag=IGN_BASE, fset=sset)
        win = [v for v in S if v + bias[k] >= T]
        emit = multiple({S[v]: [hits[k], V[min(160, v + bias[k])]] for v in win}, top=False)
        chain([([], [allS], [allS], gone), ([], [[S[v] for v in win]], [], emit), ([], [allS], [], gone)], flag=IGN_BASE, fset=sset)
    multiple({OUT: []})
    # highest total wins: drop anything not above the best so far, then anything below what follows
    lose = single({g: X for g in allV}, top=False)
    vs = sorted(V)
    chain([([[V[b]]], [[V[a] for a in vs if a <= b]], [], lose) for b in vs], flag=IGN_BASE, fset=vset)
    subs = []
    for b in vs[1:]:
        r = ot.ReverseChainSingleSubst(); r.Format = 1; low = [V[a] for a in vs if a < b]; r.Coverage = cov(low); r.Substitute = [X] * len(low); r.GlyphCount = len(low)
        r.BacktrackCoverage = []; r.BacktrackGlyphCount = 0; r.LookAheadCoverage = [cov([V[b]])]; r.LookAheadGlyphCount = 1; subs.append(r)
    lookup(8, subs, flag=IGN_BASE, fset=vset)
    # a winner only speaks once its sentence is finished, so nothing moves or vanishes while you type,
    # and deleting the full stop brings your words back
    drophit = single({h: X for h in hits}, top=False)
    chain([([], [hits], [[X]], drophit)])
    chain([([], [hits], [[BND]], None), ([], [hits], [], drophit)], flag=IGN_BASE, fset=mset(hits + [BND]))

    # ---- 5. rewrite -------------------------------------------------------
    # spaces between clauses stay real spaces, so a line can only break there
    hs = set(hits) | {BND, HID, 'hid.keep', SPK, '.notdef'}
    body = [g for g in order if g not in hs and not g.startswith('say.')]
    # Folding hidden spaces into the letter before them would close the gap Safari leaves, but then
    # Chrome stops rewriting sentences that wrap (test/typing.mjs), so they stay separate.
    tohid = single({g: HID for g in body}, top=False)
    chain([([hits + [HID]], [body], [], tohid)])
    reverse({g: HID for g in body}, hits + [HID])
    # carry the winner back to the first letter of its clause and keep only that one
    subs = []
    for h in hits:
        r = ot.ReverseChainSingleSubst(); r.Format = 1; r.Coverage = cov([HID]); r.Substitute = [h]; r.GlyphCount = 1
        r.BacktrackCoverage = []; r.BacktrackGlyphCount = 0; r.LookAheadCoverage = [cov([h])]; r.LookAheadGlyphCount = 1; subs.append(r)
    lookup(8, subs)
    drop = single({h: HID for h in hits}, top=False)
    chain([([hits + [HID]], [hits], [], drop)])
    single({BND: HID, SPK: space})
    # ss01 writes the font's words in semibold. By default they use the ordinary letters,
    # so a PDF made with the font carries the rewritten sentence as its real text.
    strong = multiple({hits[i]: [B[c] for c in t['say']] for i, t in enumerate(model['terms'])}, top=False)
    multiple({hits[i]: [cmap[ord(c)] for c in t['say']] for i, t in enumerate(model['terms'])})

    # ---- 6. put back everything the font did not understand ---------------
    spell = lambda w, ap: [L[c] if c != "'" else ap for c in w]
    multiple({**{W[w]: spell(w, AP[0]) for w in words}, **{Wc[w]: spell(w, AP[1]) for w in Wc}})
    single({**{ini[c]: L[c] for c in LOW}, **{fin[c]: L[c] for c in LOW}, **{one[c]: L[c] for c in LOW}, **{Ui[c]: U[c] for c in LOW}})
    # case comes back from the marks
    upper = single({L[c]: U[c] for c in LOW}, top=False)
    tou = single({L[c]: up[c] for c in LOW}, top=False)
    chain([([[CAP1]], [lc], [], upper), ([[CAPA]], [lc], [], tou), ([list(up.values())], [lc], [], tou)])
    single({up[c]: U[c] for c in LOW})
    single({g: HID for g in [CAP1, CAPA, DEAD, X] + allV + list(PW.values())})

    # Two empty glyphs per hidden letter: when a letter turns into a group, PDF writers record what
    # the glyphs say instead of what was typed.
    multiple({HID: ['hid.keep', 'hid.keep']})

    # ---- tables -----------------------------------------------------------
    gsub = ot.GSUB(); gsub.Version = 0x00010000
    feat = ot.Feature(); feat.FeatureParams = None; feat.LookupListIndex = main; feat.LookupCount = len(main)
    fr = ot.FeatureRecord(); fr.FeatureTag = 'calt'; fr.Feature = feat
    f2 = ot.Feature(); f2.FeatureParams = None; f2.LookupListIndex = [strong]; f2.LookupCount = 1
    r2 = ot.FeatureRecord(); r2.FeatureTag = 'ss01'; r2.Feature = f2
    gsub.FeatureList = ot.FeatureList(); gsub.FeatureList.FeatureRecord = [fr, r2]; gsub.FeatureList.FeatureCount = 2
    gsub.ScriptList = ot.ScriptList(); gsub.ScriptList.ScriptRecord = []
    for tag in ('DFLT', 'latn'):
        ls = ot.DefaultLangSys(); ls.ReqFeatureIndex = 0xFFFF; ls.FeatureIndex = [0, 1]; ls.FeatureCount = 2; ls.LookupOrder = None
        sc = ot.Script(); sc.DefaultLangSys = ls; sc.LangSysRecord = []; sc.LangSysCount = 0
        sr = ot.ScriptRecord(); sr.ScriptTag = tag; sr.Script = sc; gsub.ScriptList.ScriptRecord.append(sr)
    gsub.ScriptList.ScriptCount = 2
    # every lookup goes through an extension so offsets have 32 bits
    for lk in lookups:
        new = []
        for s in lk.SubTable:
            e = ot.ExtensionSubst(); e.Format = 1; e.ExtensionLookupType = lk.LookupType; e.ExtSubTable = s; new.append(e)
        lk.SubTable = new; lk.LookupType = 7
    gsub.LookupList = ot.LookupList(); gsub.LookupList.Lookup = lookups; gsub.LookupList.LookupCount = len(lookups)
    f['GSUB'] = newTable('GSUB'); f['GSUB'].table = gsub

    gdef = ot.GDEF(); gdef.Version = 0x00010002
    gc = ot.GlyphClassDef(); ms = set(marks)
    gc.classDefs = {g: (3 if g in ms else 1) for g in order}; gdef.GlyphClassDef = gc
    gdef.AttachList = gdef.LigCaretList = gdef.MarkAttachClassDef = None
    m = ot.MarkGlyphSetsDef(); m.MarkSetTableFormat = 1; m.Coverage = [cov(s) for s in sets]; m.MarkSetCount = len(sets)
    gdef.MarkGlyphSetsDef = m
    f['GDEF'] = newTable('GDEF'); f['GDEF'].table = gdef

    # kerning, both weights, from the source fonts' GPOS is dropped; see README
    nm = f['name']; nm.names = [n for n in nm.names if n.nameID in (0, 13, 14)]
    for i, v in {1: family, 2: 'Regular', 3: family + ' 1.0', 4: family, 5: 'Version 1.0', 6: family.replace(' ', '') + '-Regular'}.items():
        nm.setName(v, i, 3, 1, 0x409); nm.setName(v, i, 1, 0, 0)
    f['post'].formatType = 2.0; f['post'].extraNames = []; f['post'].mapping = {}
    f.save(out)
    w2 = os.path.splitext(out)[0] + '.woff2'
    web = TTFont(out); web['post'].formatType = 3.0; web.flavor = 'woff2'; web.save(w2)
    st = dict(glyphs=len(order), words=len(words), lookups=len(lookups), rules=nr, sets=len(sets),
              ttf=os.path.getsize(out), woff2=os.path.getsize(w2))
    return st


if __name__ == '__main__':
    print(compile_font(json.load(open(sys.argv[1])), sys.argv[2]))
