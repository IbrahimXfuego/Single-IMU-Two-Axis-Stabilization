"""Offline right multiplicative error-state EKF. SI angular units internally."""
from math import sin,cos,hypot,atan2,exp,radians,degrees,sqrt
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def scale(a,k): return [x*k for x in a]
def sub(a,b): return [x-y for x,y in zip(a,b)]
def unit(a): return scale(a,1/hypot(*a))
def cross(a,b):
    x,y,z=a; u,v,w=b
    return [y*w-z*v,z*u-x*w,x*v-y*u]
def skew(v):
    x,y,z=v
    return [[0,-z,y],[z,0,-x],[-y,x,0]]
def product(q,r):
    a,b=q[1:],r[1:]
    return [q[0]*r[0]-dot(a,b)]+[q[0]*y+r[0]*x+z for x,y,z in zip(a,b,cross(a,b))]
def dq(v):
    angle=hypot(*v)
    return [cos(angle/2)]+scale(v,sin(angle/2)/angle if angle else .5)
def rotate(q,v):
    return product(product(q,[0]+list(v)),[q[0]]+scale(q[1:],-1))[1:]
def eye(n): return [[float(i==j) for j in range(n)] for i in range(n)]
def transport(F,P):
    A=[[dot(f,c) for c in zip(*P)] for f in F]
    return [[dot(a,f) for f in F] for a in A]

class Filter:
    def __init__(self,acc,bias):
        self.q=[1.,0.,0.,0.]
        self.b=list(bias)
        self.up=unit(acc)
        self.g=hypot(*acc)
        self.forward=unit(cross(self.up,[0,0,1]))
        self.left=cross(self.up,self.forward)
        self.P=eye(6)
        for i in range(6): self.P[i][i]=radians(.2 if i<3 else .05)**2
    def angles(self):
        f=rotate(self.q,self.forward)
        x,y,z=[dot(f,v) for v in (self.forward,self.left,self.up)]
        return degrees(atan2(y,x)),degrees(atan2(z,hypot(x,y)))
    def step(self,gyro,a,dt,reported_gate=None):
        if not 0<dt<=.05: raise ValueError('Timing gap')
        if reported_gate not in (None,0,1):raise ValueError('Invalid gravity gate')
        self.boundary_reconciled=False
        v=scale(sub(gyro,self.b),dt)
        self.q=unit(product(self.q,dq(v)))
        F=eye(6)
        for i,row in enumerate(skew(v)):
            for j in range(3): F[i][j]-=row[j]
            F[i][i+3]=-dt
        P=self.P=transport(F,self.P)
        for i in range(6): P[i][i]+=radians(.04 if i<3 else .002)**2*dt
        # The MCU does this arithmetic in float32, the reference in float64.
        # Allow its reported branch only within a narrow numerical boundary.
        # A disagreement outside this band remains a fail-closed fault.
        mag_margin=abs(hypot(*a)-self.g)-.04
        mag_eps=2e-6
        dot_eps=3e-7
        if mag_margin>0 and (reported_gate!=1 or mag_margin>mag_eps):
            if reported_gate==1:raise ValueError('Gravity magnitude gate disagrees outside precision band')
            return False
        h=rotate([self.q[0]]+scale(self.q[1:],-1),self.up)
        z=unit(a)
        dot_margin=dot(h,z)-cos(radians(2))
        accepted=mag_margin<=0 and dot_margin>=0
        if reported_gate is not None and bool(reported_gate)!=accepted:
            if reported_gate:
                allowed=mag_margin<=mag_eps and dot_margin>=-dot_eps
            else:
                allowed=abs(mag_margin)<=mag_eps or abs(dot_margin)<=dot_eps
            if not allowed:raise ValueError('Gravity gate disagrees outside precision band')
            self.boundary_reconciled=True
            accepted=bool(reported_gate)
        if not accepted:return False
        # Two independent tangent directions, H = [skew(h),0].
        t=unit(cross(h,[0,0,1] if abs(h[2])<.9 else [1,0,0]))
        dx=[0.]*6
        for d in (t,cross(h,t)):
            H=cross(d,h)+[0.]*3
            u=[dot(row,H) for row in P]
            S=dot(H,u)+radians(.35)**2
            innovation=dot(d,sub(z,h))-dot(H,dx)
            dx=[x+y*innovation/S for x,y in zip(dx,u)]
            P=[[x-u[i]*u[j]/S for j,x in enumerate(row)] for i,row in enumerate(P)]
        self.q=unit(product(self.q,dq(dx[:3])))
        self.b=[x+y for x,y in zip(self.b,dx[3:])]
        J=eye(6)
        for i,row in enumerate(skew(dx[:3])):
            for j in range(3): J[i][j]-=.5*row[j]
        self.P=transport(J,P)
        return True
