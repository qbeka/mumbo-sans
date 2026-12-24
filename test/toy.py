import sys; sys.path.insert(0,'build')
from shape import Shaper
s=Shaper('/tmp/toy.ttf')
for t in ["when i run off the ledge i should still be able to jump bro","Fix the login page. when i HIT a guy it should FREEZE for a sec","WHY DOES NOTHING WORK. I'm at Apple","i jump off the Ledge. make sense? the edge jump also make it feel heavy with a freeze","jump high 3.5 ledger","hitting i"]: print(repr(t),'\n  ->',repr(s.read(t)))
