"""Offline actuator model. All times in integer microseconds, angles in degrees."""
from math import exp
from collections import deque

# gain (deg/tick), effective lag (us), pole time constant (us), pole count
PAN = (0.05733082466857354,45500,193050,1)
TILT = (-0.08509635978690847,27000,83500,2)

class Axis:
    def __init__(self,model,t_us,reference=1520):
        self.k,self.lag,self.tau,self.order=model
        self.ref=self.last=reference
        self.now=t_us
        self.q=deque()
        self.x=self.angle=self.target=0.
    def _segment(self,t):
        z=(t-self.now)/self.tau
        a=exp(-z)
        old=self.x-self.target
        self.x=self.target+a*old
        if self.order==2:
            self.angle=self.target+a*(self.angle-self.target+z*old)
        else:
            self.angle=self.x
        self.now=t
    def advance(self,t):
        if t<self.now:
            raise ValueError('Timestamp out of order')
        while self.q and self.q[0][0]<=t:
            due,goal=self.q.popleft()
            self._segment(due)
            self.target=goal
        self._segment(t)
        return self.angle
    def applied(self,t,ticks):
        if ticks<=0:
            raise ValueError('PWM off. End replay and reinitialize after settling.')
        self.advance(t)
        if self.last!=ticks:
            if len(self.q)>=16:
                raise ValueError('Too many pending events')
            self.q.append((t+self.lag,self.k*(ticks-self.ref)))
            self.last=ticks

def analytical(model,events,t,reference=1520):
    """Independent continuous sum of step responses at time t."""
    k,delay,tau,order=model
    angle=0.
    for stamp,width in events:
        age=t-stamp-delay
        if age>0:
            z=age/tau
            angle+=k*(width-reference)*(1-exp(-z)*(1+z if order==2 else 1))
        reference=width
    return angle
