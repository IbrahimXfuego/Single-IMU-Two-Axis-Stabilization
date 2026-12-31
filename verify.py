"""Host reference for the D2 supervisor."""
import math
from statistics import mean,pstdev
from eskf import Filter
OFF=(.012227731452618407,.005929872381221446,.14292992601087634)
SCALE=(1.0105229481809646,1.0060249608620373,1.0097266999308565)
class Reference:
    def __init__(self):self.base=[];self.el=0;self.f=None
    def update(self,dt,c,reported_gate=None):
        self.boundary_reconciled=False
        if any(abs(x)>=32767 for x in c[:6]):raise ValueError('Clipped input')
        a=[(x/16384-o)*s for x,o,s in zip(c[:3],OFF,SCALE)]
        g=[math.radians(x/131) for x in c[3:6]]
        self.el+=dt
        if self.f is None:
            self.base.append(a+g)
            if self.el<3000000:return (0,0,0.,0.)
            v=list(map(mean,zip(*self.base)));sd=list(map(pstdev,zip(*self.base)))
            if not .9<math.hypot(*v[:3])<1.1 or math.hypot(*v[:2])<.85 or max(sd[:3])>.015 or max(sd[3:])>math.radians(.7) or max(map(abs,v[3:]))>math.radians(4):raise ValueError('Stationarity check failed')
            self.f=Filter(v[:3],v[3:]);self.last=g
            return (1,0,*self.f.angles())
        used=self.f.step([(x+y)/2 for x,y in zip(g,self.last)],a,dt/1e6,reported_gate);self.last=g
        self.boundary_reconciled=self.f.boundary_reconciled
        return (1,int(used),*self.f.angles())
def delta(a,b):return (a-b+180)%360-180
