# font behaviour and speed on held-out training rambles (dev); the exam is not used here
import sys,json,time,glob,re; sys.path.insert(0,'build')
from shape import Shaper
m=json.load(open(sys.argv[2])); s=Shaper(sys.argv[1]); say={t['term']:t['say'] for t in m['terms']}
R=[(d['term'],x) for f in glob.glob('data/train/*.jsonl') for l in open(f) for d in [json.loads(l)] for x in d['r'][4::9]]
t=time.time(); o=[s.read(x) for _,x in R]; dt=(time.time()-t)/len(R)*1000
r=sum(say[k] in y for (k,_),y in zip(R,o))/len(R); q=sum(y==x for (_,x),y in zip(R,o))/len(R)
print(f'font: right {r:.3f} silent {q:.3f} wrong {1-r-q:.3f} | {dt:.2f} ms each',flush=True)
long=' '.join(x+'.' for _,x in R[::97][:25]); t=time.time(); s.glyphs(long); print('25 sentence paragraph',round((time.time()-t)*1000,1),'ms')
for q in ["bro when i run off the edge it doesnt let me jump, like give me a split second","i don't like this ui, there's too much stuff on the screen","you know what i mean?","when i hit a guy it should freeze for a tiny bit so it feels heavy","it charged me twice when i clicked pay twice","stop telling me it works when it doesnt, show me","fix the login page","what's the capital of peru"]: print('  ',q,'->',s.read(q))
