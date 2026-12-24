"""Does the font file decide exactly like the model it was built from?  usage: agree.py font model"""
import json, sys, glob, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../build')
from tune import scorer; from shape import Shaper
m = json.load(open(sys.argv[2])); f = scorer(m); s = Shaper(sys.argv[1]); n = [t['say'] for t in m['terms']]; bad = []; N = 0
R = [json.loads(l)['t'] for p in sorted(glob.glob(H + '/../data/real/*.jsonl')) for l in open(p)]
for t in R:
    t = t.rstrip('.!? ')
    if any(c in t for c in '.!?;') or set(m['blockers']) & set(t.split()): continue
    N += 1; c = f(t); fire = c and c[0][1] >= m['T']; o = s.read(t + '.')
    if (o != t + '.') != bool(fire) or fire and o != n[c[0][0]] and c[0][1] > c[1][1]: bad.append((t, c, o))
print(f'{N - len(bad)} / {N} decided the same'); [print(' ', b) for b in bad[:6]]
