"""Type like a person: report what each message ends as, and how often the display changes its mind on the way."""
import sys; sys.path.insert(0,'build')
from shape import Shaper
s=Shaper(sys.argv[1]); flips=early=0; L=[l.strip() for l in open(sys.argv[2])]
for t in L:
    ws=t.split(); seen=[]
    for i in range(1,len(ws)+1):
        p=' '.join(ws[:i]); o=s.read(p); o=o if o!=p else '-'
        if not seen or seen[-1][1]!=o: seen.append((i,o))
    path=[f'{o}@{i}' for i,o in seen if o!='-' or i>1]; flips+=max(0,len(path)-1)
    print(('   ' if seen[-1][1]=='-' else '=> ')+t+('' if not path else '\n       '+'  >  '.join(path)))
print('messages',len(L),'mind changes',flips)
