"""The first minute with it: does it help when it should, and stay quiet when it should?  usage: everyday.py model.json [font.ttf]  (never tune on this)"""
import json, sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../build')
from tune import scorer
m = json.load(open(sys.argv[1])); f = scorer(m); terms = [t['term'] for t in m['terms']]; say = {t['say']: t['term'] for t in m['terms']}
R = [json.loads(l) for l in open(H + '/../data/everyday_test.jsonl')]
import glob; seen = {json.loads(l)['t'].strip().lower().rstrip('.!? ') for p in glob.glob(H + '/../data/real/*.jsonl') for l in open(p)}
n0 = len(R); R = [d for d in R if d['t'].strip().lower().rstrip('.!? ') not in seen]; print(n0 - len(R), 'left out because training had the same words')
if len(sys.argv) > 2:
    from shape import Shaper
    s = Shaper(sys.argv[2])
    def got(t):
        t = t.rstrip('.!? ') + '.'; o = s.read(t); return None if o == t else say.get(o, o)
else: got = lambda t: (lambda c: terms[c[0][0]] if c and c[0][1] >= m['T'] else None)(f(t))
P = [d for d in R if d['ok']]; N = [d for d in R if not d['ok']]; g = [(d, got(d['t'])) for d in P]
ok = sum(x in d['ok'] for d, x in g); no = sum(x is None for _, x in g); fp = sum(got(d['t']) is not None for d in N)
print(f"should help {len(P)}: helped {ok/len(P):.0%}, wrong {(len(P)-ok-no)/len(P):.0%}, did nothing {no/len(P):.0%} | should leave alone {len(N)}: changed {fp/len(N):.0%}")
