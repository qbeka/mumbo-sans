import sys,subprocess; sys.path.insert(0,'build')
from shape import Shaper
p=sys.argv[1]; s=Shaper(p); T=[l.rstrip('\n') for l in open(sys.argv[2])]
o=subprocess.run(['/tmp/ct',p],input='\n'.join(T)+'\n',capture_output=True,text=True).stdout.split('\n')
def rd(gs): return ''.join(chr(int(g[4:],16)) if g.startswith('say.') else '' if g in('hid','hid.keep','DEL') else s.rev.get(g,'<'+g+'>') for g in gs)
ok=0
for t,l in zip(T,o):
    a,b=s.read(t),rd(l.split()); ok+=a==b
    if a!=b and len(sys.argv)<4: print('DIFF',t,'\n HB',a,'\n CT',b)
print(ok,'/',len(T),'identical')
