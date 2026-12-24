"""Train nonnegative word->term evidence that the font can add up exactly.
score(term) = sum of integer weights of the words in the clause; fire the best term if score >= T."""
import json, glob, os, re, random, sys, collections
import numpy as np, torch, torch.nn.functional as F
from wordfreq import top_n_list
from model2vec import StaticModel
P = os.path.dirname(os.path.abspath(__file__)) + '/../'; sys.path.insert(0, P + 'build')
import argparse, time
torch.set_num_threads(int(os.environ.get('TH', 3)))
ap = argparse.ArgumentParser()
ap.add_argument('--T', type=int, default=6); ap.add_argument('--Q', type=int, default=6)
ap.add_argument('--l1', type=float, default=2e-4); ap.add_argument('--vocab', type=int, default=16000)
ap.add_argument('--epochs', type=int, default=60); ap.add_argument('--drop', type=float, default=.3); ap.add_argument('--swap', type=float, default=.3); ap.add_argument('--dlr', type=float, default=2e-3); ap.add_argument('--dwd', type=float, default=0); ap.add_argument('--init', type=float, default=.35); ap.add_argument('--rank', type=int, default=256); ap.add_argument('--awd', type=float, default=.1); ap.add_argument('--secs', type=float, default=50); ap.add_argument('--lex', type=float, default=.5); ap.add_argument('--fake', type=float, default=.3); ap.add_argument('--ce', type=float, default=.3); ap.add_argument('--wrong', type=float, default=1.5); ap.add_argument('--fp', type=float, default=2); ap.add_argument('--bi', type=int, default=1500); ap.add_argument('--levels', default='2,3,5,7'); ap.add_argument('--noise', type=float, default=.12); ap.add_argument('--scale', type=float, default=5); ap.add_argument('--dead', type=float, default=1); ap.add_argument('--real', type=int, default=3); ap.add_argument('--temp', type=float, default=.35); ap.add_argument('--full', action='store_true')
ap.add_argument('--bias', type=float, default=1.0); ap.add_argument('--out', default=P + 'build/model.json')
a = ap.parse_args(); torch.manual_seed(1); random.seed(1); np.random.seed(1)

terms = [dict(zip(('term', 'say', 'mean'), l.strip().split('|'))) for l in open(P + 'data/concepts.txt') if l.strip() and l[0] != '#']
ti = {t['term']: i for i, t in enumerate(terms)}; K = len(terms)
BL = ['also', 'plus']
def clauses(s): return [c for c in re.split(r'[.!?;]+(?=\s|$)|\b(?=also\b|plus\b)', s.lower().replace('\u2019', "'")) if c.strip()]
def toks(s): return [w for w in re.findall(r"[a-z]+(?:'[a-z]+)*", s.lower().replace('\u2019', "'")) if len(w) > 1]
PSET = set()
def units(ws): return ws + [p for p in map(' '.join, zip(ws, ws[1:])) if p in PSET] if PSET else ws
tr, dv = [], []
for f in glob.glob(P + 'data/train/*.jsonl'):
    for l in open(f):
        d = json.loads(l); k = ti.get(d['term'])
        if k is None: print('unknown', d['term']); continue
        for i, r in enumerate(d['r']): (dv if (i % 9 == 4 and not a.full) else tr).append((toks(r), k, r))
for t in terms: tr.append((toks(t['mean']), ti[t['term']], t['mean']))
from tune import held
REAL = list({d['t']: d for f in sorted(glob.glob(P + 'data/real/*.jsonl')) for l in open(f) for d in [json.loads(l)]}.values())
# vague asks that were once labelled "leave alone"
RE = json.load(open(P + 'data/relabel.json')); RE = {k.strip(): v for k, v in RE.items()}
REAL = [d for d in REAL if d['t'].strip() not in RE or d['term']] + [dict(t=k, term=v) for k, v in RE.items()]
for i, d in enumerate(REAL):
    k = K if d['term'] is None else ti.get(d['term'])
    if k is None: continue
    if held(d['t']): dv.append((toks(d['t']), k, d['t']))
    else: tr += [(toks(d['t']), k, d['t'])] * a.real
for t in terms: tr += [(toks(t['say']), ti[t['term']], t['say'])] * 4
for i, l in enumerate([l for f in sorted(glob.glob(P + 'data/train/none*.txt')) for l in open(f) if l.strip() not in RE]): (dv if (i % 9 == 4 and not a.full) else tr).append((toks(l), K, l.strip()))
print(len(tr), len(dv), len({x[1] for x in tr}))
LX = {}
for f in glob.glob(P + 'data/lexicon/*.jsonl'):
    for l in open(f):
        d = json.loads(l)
        if d['term'] in ti: LX[ti[d['term']]] = {w.lower(): float(q) for w, q in d['w'].items() if re.fullmatch(r"[a-z]+(?:'[a-z]+)*", w.lower()) and len(w) > 1}
df = collections.Counter(w for m in LX.values() for w in m)
def fake():
    k = random.choice(list(LX)); m = LX[k]; ws = list(m)
    return (random.choices(ws, [m[w] ** 2 / df[w] ** .5 for w in ws], k=random.randint(3, 7)) + random.choices(filler, k=random.randint(2, 7)), k, '')
COMMON = [w for w in top_n_list('en', 3000) if re.fullmatch(r'[a-z]{2,}', w)]
def noise(): return (random.choices(COMMON, weights=[1 / (i + 30) for i in range(len(COMMON))], k=random.randint(5, 16)), K, '')
cnt = collections.Counter(w for m in LX.values() for w in m) + collections.Counter(w for x in tr for w in x[0])
filler = [w for x in tr if x[1] == K for w in x[0]]
# word pairs that lean toward few terms, matched as one unit
bc, bt = collections.Counter(), collections.defaultdict(collections.Counter)
for x in tr:
    for p in set(zip(x[0], x[0][1:])): bc[p] += 1; bt[p][x[1]] += 1
def lean(p):
    k, n = bt[p].most_common(1)[0]; return -1 if k == K else n * np.log(n * K / bc[p] / 4 + 1e-9)
PAIRS = [' '.join(p) for p in sorted([p for p, n in bc.items() if n >= 4], key=lean, reverse=True)[:a.bi]] if a.bi else []
V = list(dict.fromkeys([w for w, c in cnt.items()] + [w for w in top_n_list('en', a.vocab) if re.fullmatch(r"[a-z]+(?:'[a-z]+)*", w) and len(w) > 1]))
PSET.update(PAIRS); V += PAIRS
vi = {w: i for i, w in enumerate(V)}
E = StaticModel.from_pretrained('minishlab/potion-base-32M').encode(V, show_progress_bar=False)
E = torch.tensor(E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-9)).float()
seen = torch.tensor([float(w in cnt or w in PSET) for w in V])
nn_ = []
for i in range(0, len(V), 2000): nn_.append((E[i:i+2000] @ E.T).topk(9)[1][:, 1:])
nn_ = torch.cat(nn_)
D = E.shape[1]
A = torch.nn.Parameter(torch.randn(D, a.rank) * .06); C = torch.nn.Parameter(torch.randn(a.rank, K) * .06)
N = torch.full((len(V), K + 1), 0.)
for x in tr:
    for w in set(units(x[0])): N[vi[w], x[1]] += 1
pk = torch.tensor([sum(1 for x in tr if x[1] == k) for k in range(K + 1)]).float()
lo = torch.log((N[:, :K] + .02) / (pk[:K] + 1)) - torch.log((N.sum(1, keepdim=True) - N[:, :K] + 3) / (len(tr) - pk[:K]))
dl0 = torch.where(N[:, :K] > 0, lo * a.init, torch.zeros(()))
for k, m in LX.items():
    for w, q in m.items(): dl0[vi[w], k] += a.lex * q / df[w] ** .5
dl = torch.nn.Parameter(dl0); b = torch.nn.Parameter(torch.tensor(-.1)); g = torch.nn.Parameter(torch.zeros(len(V), 1))
DV = torch.device(os.environ.get('DEV', 'mps' if torch.backends.mps.is_available() else 'cpu'))
E, seen = E.to(DV), seen.to(DV)
A, C, dl, b, g = (torch.nn.Parameter(p.data.to(DV)) for p in (A, C, dl, b, g))
opt = torch.optim.AdamW([{'params': [A, C], 'lr': 3e-3, 'weight_decay': a.awd}, {'params': [dl], 'lr': a.dlr, 'weight_decay': a.dwd}, {'params': [b, g], 'lr': 1e-2, 'weight_decay': 0}])
LV = [0] + [int(x) for x in a.levels.split(',')]; a.Q = LV[-1]
def snap(w):
    lv = torch.tensor(LV, device=w.device, dtype=w.dtype); return lv[torch.bucketize(w.contiguous(), (lv[1:] + lv[:-1]) / 2)]
HI, LO = 20, -12
bk = torch.nn.Parameter(torch.zeros(K, device=DV)); opt.add_param_group({'params': [bk], 'lr': 1e-2, 'weight_decay': 0})
def bias(hard):
    x = bk * 6; return x + (x.round() - x).detach() if hard else x
def weights(hard, u=None):
    x = (E @ A @ C) + dl * seen[:, None] if u is None else (E[u] @ A @ C) + dl[u] * seen[u][:, None]
    x = x * a.scale
    w = torch.sign(x) * F.relu(x.abs() - a.dead)            # a dead zone keeps most weights at zero
    w = w.clamp(LO, HI)
    return w + (w.round() - w).detach() if hard else w
nnl = nn_.tolist()
def bags(xs, aug):
    rows = []
    for x in xs:
        r = []
        for w in units(x[0][:48]):
            j = vi.get(w)
            if j is None: continue
            if aug:
                u = random.random()
                if u < a.drop: continue
                if u < a.drop + a.swap: j = nnl[j][random.randrange(8)]
            r.append(j)
        rows.append(r)
    m = max(1, max(map(len, rows))); return torch.tensor([r + [len(V)] * (m - len(r)) for r in rows], device=DV)
def score(ix, W): return torch.cat([W, W.new_zeros(1, K)])[ix].sum(1) + bias(True)
def ev(xs, W):
    S = torch.cat([score(bags(xs[i:i+500], False), W) for i in range(0, len(xs), 500)]).cpu(); m, p = S.max(1); y = torch.tensor([x[1] for x in xs]); fire = m >= a.T; pos = y < K
    return dict(right=(fire & (p == y))[pos].float().mean().item(), wrong=(fire & (p != y))[pos].float().mean().item(), silent=(~fire)[pos].float().mean().item(), false_none=fire[~pos].float().mean().item() if (~pos).any() else 0, top1=(p == y)[pos].float().mean().item())
if __name__ == '__main__':
    t0 = time.time(); el = 0; base = [q['lr'] for q in opt.param_groups]
    for ep in range(a.epochs):
        for q, lr in zip(opt.param_groups, base): q['lr'] = lr * (.08 + .92 * max(0, 1 - max(0, el / a.secs - .4) / .6))
        random.shuffle(tr); el = time.time() - t0; hard = ep >= a.epochs // 2 or el > a.secs / 2
        if el > a.secs: break
        for i in range(0, len(tr), 512):
            xs = tr[i:i+512] + [fake() for _ in range(int(512 * a.fake))] + [noise() for _ in range(int(512 * a.noise))]; ix = bags(xs, True).cpu(); u, inv = ix.unique(return_inverse=True); pad = u[-1] == len(V)
            if pad: u = u[:-1]
            W = weights(hard, u.to(DV)); S = torch.cat([W, W.new_zeros(1, K)])[inv.to(DV)].sum(1) + bias(hard); y = torch.tensor([x[1] for x in xs], device=DV)
            lg = torch.cat([S, torch.full((len(xs), 1), a.T - .5, device=DV)], 1) * a.temp
            wt = torch.where(y == K, 1.5 * a.bias, 1.0)
            loss = (F.cross_entropy(lg, y, reduction='none', label_smoothing=.02) * wt).mean() + a.l1 * W.abs().sum(1).mean() * len(u) / len(V) * 3
            if hard:
                p = lg.softmax(1); pr = p.gather(1, y[:, None])[:, 0]; pn = p[:, K]
                risk = torch.where(y == K, a.fp * (1 - pn), a.wrong * (1 - pr - pn) - pr)
                loss = a.ce * loss + 2 * risk.mean() + a.l1 * W.abs().sum(1).mean() * len(u) / len(V) * 3
            opt.zero_grad(); loss.backward(); opt.step()
        if ep % 10 == 9:
            with torch.no_grad():
                W = weights(True).round(); print(ep, round(loss.item(), 3), 'nnz', int((W != 0).sum()), 'words', int((W.abs().sum(1) > 0).sum()), {k: round(v, 3) for k, v in ev(dv or tr, W).items()}, flush=True)
    with torch.no_grad():
        W = weights(True).round(); print('END', sys.argv[1:], ep, 'nnz', int((W != 0).sum()), 'words', int((W.abs().sum(1) > 0).sum()), {k: round(v, 3) for k, v in ev(dv or tr, W).items()}, flush=True)
        W = W.int().cpu().numpy()
    words = {}
    for i, w in enumerate(V):
        ks = np.nonzero(W[i])[0]
        if len(ks): words[w] = [[int(k), int(W[i, k])] for k in ks]
    json.dump(dict(T=a.T, bias=[int(x) for x in bias(True).tolist()], blockers=BL, terms=[dict(term=t['term'], say=t['say'], mean=t['mean']) for t in terms], words=words), open(a.out, 'w'))
