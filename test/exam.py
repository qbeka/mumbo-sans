"""Grade the real font file (not the model) on the blind exam. usage: exam.py font.ttf [model.json]"""
import sys, json, glob, os, collections, time; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../build')
from shape import Shaper
s = Shaper(sys.argv[1]); M = json.load(open(sys.argv[2] if len(sys.argv) > 2 else H + '/../build/model.json'))
say = {t['term']: t['say'] for t in M['terms']}; kept = set(M.get('kept', say))
r = collections.Counter(); per = collections.defaultdict(collections.Counter); conf = collections.Counter(); miss = []
def grade(text, term):
    out = s.read(text.rstrip('.!? ') + '.'); got = [k for k, v in say.items() if v in out]
    return 'silent' if not got else 'right' if term in got else 'wrong', got
t0 = time.time(); n = 0
for f in glob.glob(H + '/../data/exam/[abc].jsonl'):
    for l in open(f):
        d = json.loads(l)
        if d['term'] not in kept: r['cut'] += len(d['r']); continue
        for x in d['r']:
            g, got = grade(x, d['term']); r[g] += 1; per[d['term']][g] += 1; n += 1
            if g == 'wrong': conf[(d['term'], got[0])] += 1; miss.append((d['term'], got[0], x))
tot = r['right'] + r['wrong'] + r['silent']
none = [l.strip() for l in open(H + '/../data/exam/none.txt')]; none = [x.rstrip('.!? ') + '.' for x in none]; fp = [(x, s.read(x)) for x in none if s.read(x) != x]
print(f"exam: {tot} rambles, {len(per)} terms | right {r['right']/tot:.1%}  wrong {r['wrong']/tot:.1%}  silent {r['silent']/tot:.1%} | when it speaks {r['right']/(r['right']+r['wrong']):.1%} right | plain messages changed {len(fp)}/{len(none)} | {1000*(time.time()-t0)/(n+2*len(none)):.2f} ms each")
R = [json.loads(l) for l in open(H + '/../data/newuser_test.jsonl')]; c = collections.Counter(); odd = []
for d in R:
    x = d['t'].rstrip('.!? ') + '.'; o = s.read(x); want = say.get(d['term'])
    k = ('kept ok' if want is None else 'missed') if o == x else 'swap right' if o == want else 'swap wrong'; c[k] += 1
    if k == 'swap wrong': odd.append((x, o, d['term']))
print('new users, 400 messages:', dict(c), f"| {c['swap right']/(c['swap right']+c['swap wrong']):.0%} of swaps right, {c['swap wrong']/len(R):.1%} of messages swapped wrongly")
bad = [v for v in say.values() if s.read(v) != v]; print('its own sentences survive:', len(say) - len(bad), '/', len(say), bad[:5])
if '-v' in sys.argv:
    for x in conf.most_common(25): print(x)
    for x in fp[:15]: print(x)
    for x in odd: print(x)
