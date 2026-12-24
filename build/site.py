"""Put the font, the demo evidence and the wall of words into site/ and extension/. usage: site.py font.ttf model.json"""
import sys, json, glob, os, shutil, html, random
H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../'; sys.path.insert(0, H)
from shape import Shaper
ttf, mj = sys.argv[1:3]; m = json.load(open(mj)); s = Shaper(ttf); T = [t for t in m['terms'] if not t.get('vague')]
first = {t['term']: i for i, t in enumerate(T)}; home = [first[t['term']] for t in m['terms']]   # the small brain speaks for the same terms
stats = json.load(open(R + 'dist/stats.json')) if os.path.exists(R + 'dist/stats.json') else {}
for d in ('site', 'extension'):
    shutil.copy(ttf, R + d + '/MumboSans-Regular.ttf'); shutil.copy(ttf.replace('.ttf', '.woff2'), R + d + '/MumboSans-Regular.woff2')
    shutil.copy(R + 'cli/read.mjs', R + d); os.makedirs(R + d + '/hb', exist_ok=True)
    for f in ('index.mjs', 'harfbuzz.js', 'harfbuzz.wasm'): shutil.copy(R + 'node_modules/harfbuzzjs/dist/' + f, R + d + '/hb')
# one ramble per term that this exact font gets right, not too long
pool = {}
for f in glob.glob(R + 'data/train/*.jsonl'):
    for l in open(f): d = json.loads(l); pool.setdefault(d['term'], []).extend(d['r'])
for f in sorted(glob.glob(R + 'data/real/*.jsonl')):
    for l in open(f): d = json.loads(l); d['term'] and pool.setdefault(d['term'], []).append(d['t'])
random.seed(4); wall = []
for t in T:
    c = sorted((x for x in pool.get(t['term'], []) if len(x) < 90 and x[-1] not in '.!?'), key=lambda x: abs(len(x) - 55))
    x = next((x + '.' for x in c[:40] if s.read(x + '.') == t['say']), None)
    if x: wall.append((t['say'], x))
wall.sort(key=lambda x: x[0].lower())
page = open(R + 'site/index.src.html').read()
page = page.replace('<!--WALL-->', '\n'.join(f'<li tabindex="0">{html.escape(x, quote=False)}</li>' for _, x in wall))
page = page.replace('<!--RULES-->', f"{stats.get('rules', 0):,}").replace('<!--SCORE-->', stats.get('score', ''))
open(R + 'site/index.html', 'w').write(page)
demos = [d for d in json.load(open(R + 'data/demos.json')) ]
for d in demos: print('demo:', s.read(d))
# only for lifting words on the page: the evidence that speaks for each term
words = {}
for w, row in m['words'].items():
    for k, q in row:
        if q > 1 and ' ' not in w: d = words.setdefault(w, {}); d[home[k]] = max(d.get(home[k], 0), min(q, 9))
json.dump(dict(say=[t['say'] for t in T], demos=demos, words=words), open(R + 'site/evidence.json', 'w'), separators=(',', ':'))
print('wall', len(wall), 'evidence kb', os.path.getsize(R + 'site/evidence.json') // 1024)
