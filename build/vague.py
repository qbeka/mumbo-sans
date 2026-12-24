"""The second, small brain: short vague asks ("its ugly", "why is it so slow").
Every word it does not know as an everyday word leaves an OUT mark, which counts against it.
usage: vague.py model.json out.json [T] [margin]"""
import json, sys, glob, os, collections, numpy as np, torch
P = os.path.dirname(os.path.abspath(__file__)) + '/../'; sys.path.insert(0, P + 'build')
from tune import toks, held, scorer
torch.manual_seed(0); rng = np.random.default_rng(0)
m = json.load(open(sys.argv[1])); T = int(sys.argv[3]) if len(sys.argv) > 3 else 24; margin = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
KS = ['polish', 'game juice', 'simplify', 'obvious next step', 'tight copy', 'next move', 'honest critique', 'root cause', 'profiling', 'self-critique', 'divergent options', 'scope', 'restate']
ki = {k: i for i, k in enumerate(KS)}; none = len(KS)
RE = {k.strip(): v for k, v in json.load(open(P + 'data/relabel.json')).items()}
real = {d['t'].strip(): d['term'] for p in sorted(glob.glob(P + 'data/real/*.jsonl')) for l in open(p) for d in [json.loads(l)]}; real.update(RE)
pos = [(t, ki[k]) for t, k in real.items() if k in ki]
src = [json.loads(l) for p in sorted(glob.glob(P + 'data/real/everyday*.jsonl')) for l in open(p)]; ev = [d['t'] for d in src if d['term']] + list(RE)
FILL = 'pls please plz bro yo hey can could you u ur just lol lmao ngl tbh omg um uh ok okay so man dude idk like really very kinda kind of sorta way super for me my mine this that it its it\'s the a an is are was be to and but i im i\'m i\'ll we now right here again still all at do does did have has get got with on in one thing stuff everything whole some more less much too not dont don\'t doesnt doesn\'t'.split()
cnt = collections.Counter(w for t in ev if not held(t) for w in set(toks(t)))
vocab = {w for w, c in cnt.items() if c >= int(os.environ.get('MIN', 2))} | {w for w in FILL if len(w) > 1}
nul = [t for t, k in real.items() if k is None] + [l.strip() for p in sorted(glob.glob(P + 'data/train/none*.txt')) for l in open(p) if l.strip() not in RE]
other = [(t, none) for t, k in real.items() if k and k not in ki] + [(x, none) for p in sorted(glob.glob(P + 'data/train/*.jsonl')) for l in open(p) for d in [json.loads(l)] if d['term'] not in ki for x in d['r']]
outs = lambda t: sum(x not in vocab for x in toks(t))
rows = [(t, y) for t, y in pos + [(t, none) for t in nul] + other if outs(t) <= 2]
feat = lambda t: (lambda w: [x if x in vocab else 'OUT' for x in w] + [' '.join(p) for p in zip(w, w[1:]) if p[0] in vocab and p[1] in vocab])(toks(t))
own = [t['say'].rstrip('.') for t in m['terms']]   # the font must never rewrite its own words
tr, dv = [r for r in rows if not held(r[0])] + [(x, none) for x in own] * 3, [r for r in rows if held(r[0])]
pre, post = ['can you', 'pls', 'bro', 'ok', 'hey can you', 'can u', 'yo', 'um', 'ngl', 'i think', 'please'], ['pls', 'please', 'lol', 'bro', 'for me', 'ngl', 'tbh', 'again', 'man', 'thanks']
aug = tr + [((rng.choice(pre) + ' ' if rng.random() < .6 else '') + t + (' ' + rng.choice(post) if rng.random() < .6 else ''), y) for _ in range(3) for t, y in tr]
fc = collections.Counter(f for t, _ in aug for f in set(feat(t))); F = sorted(f for f, c in fc.items() if ' ' not in f or c >= 4); fi = {f: i for i, f in enumerate(F)}
def X(R):
    M = torch.zeros(len(R), len(F))
    for i, (t, _) in enumerate(R):
        for f in feat(t):
            if f in fi: M[i, fi[f]] += 1
    return M
Xa, ya, Xd, yd = X(aug), torch.tensor([y for _, y in aug]), X(dv), torch.tensor([y for _, y in dv])
W = torch.zeros(len(F), len(KS), requires_grad=True); b = torch.full((len(KS),), -2., requires_grad=True)
opt = torch.optim.Adam([W, b], .03); cw = torch.ones(len(KS) + 1); cw[none] = 2.
HN = float(os.environ.get('HN', 8)); hard = {t for t, k in real.items() if k is None} | set(own); hv = torch.tensor([HN if t.strip() in hard or i >= len(tr) and tr[(i - len(tr)) % len(tr)][0].strip() in hard else 1. for i, (t, _) in enumerate(aug)])
pw = torch.where(ya == none, hv / float(hv[ya == none].sum()), torch.tensor(1. / int((ya != none).sum())))
lg = lambda M: torch.cat([M @ W + b, torch.zeros(len(M), 1)], 1)
for s in range(700):
    j = torch.multinomial(pw, 512, True); loss = torch.nn.functional.cross_entropy(lg(Xa[j]), ya[j], weight=cw) + float(os.environ.get('L1', 2e-5)) * W.abs().sum(); opt.zero_grad(); loss.backward(); opt.step()
SC = 5; Q = (W.detach() * SC).round().int().clamp(-60, 60); B = ((b.detach() - margin) * SC).round().int() + T
print('words', len(vocab), 'rows', len(tr), 'weights', int((Q != 0).sum()), 'top totals', int((Xd.int() @ Q + B).max()))
n0 = len([t for t in m['terms'] if not t.get('vague')]); byt = {t['term']: t for t in m['terms']}
m['T'] = T; m['terms'] += [dict(byt[k], vague=True) for k in KS]; m['bias'] += [int(x) for x in B]; m['vague'] = sorted(vocab)
for f, i in fi.items():
    row = [[n0 + k, int(Q[i, k])] for k in range(len(KS)) if Q[i, k]]
    if row: m['words'].setdefault(f, []).extend(row)
m['out'] = [[n0 + k, int(min(0, Q[fi['OUT'], k]))] for k in range(len(KS))]; m['words'].pop('OUT', None)
for w in vocab: m['words'].setdefault(w, [])
json.dump(m, open(sys.argv[2], 'w'))
if __name__ == '__main__':
    f = scorer(m); N = [t['term'] for t in m['terms']]
    H = [d for d in src if held(d['t'])]; g = lambda t: (lambda c: N[c[0][0]] if c and c[0][1] >= T else None)(f(t))
    p = [d for d in H if d['term']]; z = [d for d in H if not d['term']]
    print(f"everyday held-out: right {sum(g(d['t']) == d['term'] for d in p)} other {sum(g(d['t']) not in (None, d['term']) for d in p)} silent {sum(g(d['t']) is None for d in p)} of {len(p)} | changed {sum(g(d['t']) is not None for d in z)}/{len(z)}")
    lv = [json.loads(l)['t'] for p in glob.glob(P + 'data/real/leave_*.jsonl') for l in open(p)]; lv = [t for t in lv if held(t)]; print('ordinary chat changed', sum(g(t) is not None for t in lv), '/', len(lv), '| own sentences rewritten', [t for t in own if g(t) and byt[g(t)]['say'].rstrip('.') != t])
    z = [t for t in nul if held(t)]; bad = [(t, g(t)) for t in z if g(t)]; print('held-out plain messages changed', len(bad), '/', len(z), bad[:12])
