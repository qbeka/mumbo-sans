"""What happens to ordinary messages. usage: newuser.py model.json file.jsonl [every nth, offset]"""
import sys, json, os, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../build'); from tune import scorer, held
m = json.load(open(sys.argv[1])); f = scorer(m); names = [t['term'] for t in m['terms']]
R = [json.loads(l) for p in sorted(glob.glob(sys.argv[2])) for l in open(p)]
if len(sys.argv) > 3 and sys.argv[3] == 'dev': R = [d for d in {d['t']: d for d in R}.values() if held(d['t'])]
S = [(d, f(d['t'])) for d in R]; pos = sum(d['term'] is not None for d, _ in S)
for T in range(14, 42, 3):
    fire = [(d, names[c[0][0]]) for d, c in S if c and c[0][1] >= T]; ok = sum(d['term'] == n for d, n in fire); rel = sum(d['term'] is not None and d['term'] != n for d, n in fire)
    print(f"T{T} swaps {len(fire)}/{len(S)} | correct {ok} ({ok/max(1,len(fire)):.0%}) other concept {rel} should not swap {len(fire)-ok-rel} | found {ok}/{pos}")
