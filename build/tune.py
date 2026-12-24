"""Held-out trade-off of a trained model at different thresholds, plus its confusions. usage: tune.py model.json [-v]"""
import json, re, glob, collections, sys, os
P = os.path.dirname(os.path.abspath(__file__)) + '/../'
def held(t):
    import hashlib; return hashlib.md5(t.encode()).digest()[0] % 8 == 0   # a message is always on the same side
def toks(s): return [w for w in re.findall(r"[a-z]+(?:'[a-z]+)*", s.lower().replace('\u2019', "'")) if len(w) > 1]
def scorer(m):
    W = m['words']; E = set(m.get('vague', []))
    def f(x):
        ws = toks(x); c = collections.Counter({k: b for k, b in enumerate(m.get('bias', []))})
        for u in ws + [' '.join(p) for p in zip(ws, ws[1:])]:
            for k, q in W.get(u, []): c[k] += q
        if E:
            o = sum(w not in E for w in ws)   # words the small brain does not know count against it
            for k, q in m['out']: c[k] += o * q
        return c.most_common(2)
    return f
def dev():
    ti = {}; R = []
    for l in open(P + 'data/concepts.txt'):
        if l.strip() and l[0] != '#': ti[l.split('|')[0]] = len(ti)
    for f in sorted(glob.glob(P + 'data/train/*.jsonl')):
        for l in open(f):
            d = json.loads(l); R += [(ti[d['term']], x) for x in d['r'][4::9]]
    N = [l.strip() for l in [l for f in sorted(glob.glob(P + 'data/train/none*.txt')) for l in open(f)][4::9]]
    return R, N, list(ti)
if __name__ == '__main__':
    m = json.load(open(sys.argv[1])); f = scorer(m); R, N, names = dev()
    s = [(k, f(x), x) for k, x in R]; n = [(f(x), x) for x in N]
    for T in range(m['T'], m['T'] + 14, 1 if 'bias' not in m else 2):
        r = sum(bool(c) and c[0][1] >= T and c[0][0] == k for k, c, _ in s); w = sum(bool(c) and c[0][1] >= T and c[0][0] != k for k, c, _ in s)
        print(f"T{T} right {r/len(s):.3f} wrong {w/len(s):.3f} silent {1-(r+w)/len(s):.3f} precision {r/(r+w):.3f} plain changed {sum(bool(c) and c[0][1] >= T for c, _ in n)/len(n):.3f}")
    if '-v' in sys.argv:
        for (a, b), q in collections.Counter((names[k], names[c[0][0]]) for k, c, _ in s if c and c[0][0] != k).most_common(30): print(q, a, '->', b)
