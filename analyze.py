"""Replay the local model independently and report orientation error. No ground truth."""
import argparse,csv,json,math
from collections import deque
from pathlib import Path
from statistics import mean
from wide_map import PAN,TILT,angle,wide_bounds
MASK=(1<<32)-1
def clamp(x,lo,hi):return max(lo,min(hi,x))
class Model:
    def __init__(self,at,wide=False):
        self.wide=wide;self.last=at;self.queue=deque();self.p=1495;self.t=1510
        self.qp=self.qt=self.bp=self.bt=self.rp=self.rt=self.lp=self.lt=0.
    def advance(self,at,ep,et):
        elapsed=(at-self.last)&MASK
        if elapsed==0:return
        if elapsed>50000:raise ValueError("Model time gap")
        self.last=at;dt=elapsed/1e6
        while self.queue and ((at-self.queue[0][0]-60000)&MASK)<(1<<31):
            _,self.p,self.t=self.queue.popleft()
        self.qp+=dt/(.29+dt)*((angle(PAN,self.p) if self.wide else .10*(self.p-1495))-self.qp)
        self.qt+=dt/(.16+dt)*((angle(TILT,self.t) if self.wide else .13*(self.t-1510))-self.qt)
        bp,bt=ep-self.qp,et-self.qt
        self.rp+=dt/(.20+dt)*(clamp((bp-self.bp)/dt,-30,30)-self.rp)
        self.rt+=dt/(.20+dt)*(clamp((bt-self.bt)/dt,-30,30)-self.rt)
        self.bp,self.bt=bp,bt
        self.lp=clamp(.12*self.rp,-1.5,1.5);self.lt=clamp(.10*self.rt,-1.5,1.5)
    def event(self,at,p,t):self.queue.append((at,p,t))
    def vector(self):return [self.qp,self.qt,self.bp,self.bt,self.lp,self.lt]

def analyze(path):
    with path.open(newline="") as f:rows=list(csv.DictReader(f))
    if not rows or rows[0]["tag"]!="D2":raise ValueError("Wrong capture format")
    if int(rows[-1]["mode"])!=3 or any(int(r["fault"]) for r in rows):raise ValueError("Incomplete/faulted trial")
    active=[r for r in rows if int(r["mode"]) in (2,5,6,7)]
    if not active:raise ValueError("No active samples")
    start=int(active[0]["us"]);m=Model(start,wide=int(active[0]["mode"])==7);last=(1495,1510)
    errs=[0.]*6;win=[];all_errors=[];sat=[0,0]
    names="model_pan_mdeg model_tilt_mdeg base_pan_mdeg base_tilt_mdeg lead_pan_mdeg lead_tilt_mdeg".split()
    for r in active:
        at=int(r["us"]);ep,et=[int(r[k])/1000 for k in ("err_pan_mdeg","err_tilt_mdeg")]
        m.advance(at,ep,et)
        for i,(v,k) in enumerate(zip(m.vector(),names)):
            errs[i]=max(errs[i],abs(v-int(r[k])/1000))
        w=(int(r["pan_ticks"]),int(r["tilt_ticks"]))
        if w!=last:m.event(int(r["applied_us"]),*w);last=w
        if m.wide and not wide_bounds(*w):raise ValueError("Wide envelope violation")
        sat[0]+=w[0] in ((1120,1770) if m.wide else (1450,1540))
        sat[1]+=w[1] in ((1110,1660) if m.wide else (1420,1600))
        all_errors.append((ep,et))
        if 10<=((at-start)&MASK)/1e6<15:win.append((ep,et))
    def metrics(a):
        if not a:return None
        return {"samples":len(a),"rms_deg":[math.sqrt(mean(x[i]**2 for x in a)) for i in range(2)],
                "peak_abs_deg":[max(abs(x[i]) for x in a) for i in range(2)]}
    result={"mode":int(active[0]["mode"]),"model_replay_max_error_deg":dict(zip(names,errs)),
            "model_replay_pass":max(errs)<.02,"active":metrics(all_errors),
            "window_10_to_15_s":metrics(win),"saturation_fraction":[n/len(active) for n in sat],
            "limitations":"Relative orientation estimate; model-derived base not independently observable; matched disturbance required for controller comparison."}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("capture",type=Path);a=p.parse_args()
    result=analyze(a.capture);print(json.dumps(result,indent=2))
    if not result["model_replay_pass"]:raise SystemExit(1)
