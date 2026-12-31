"""Run offline, without serial, motor power or a board."""
from pathlib import Path
from math import hypot,sqrt
from statistics import fmean as mean,median
import csv,json
from actuator import Axis,PAN,TILT,analytical

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
OUT.mkdir(exist_ok=True)
def run(name,source,model,delta):
    tilt=model==TILT
    base=ROOT/'input'/source
    with base.with_suffix('.csv' if tilt else '.counts').open(newline='') as f:
        lines=csv.reader(f)
        if tilt:next(lines)
        rows=[list(map(int,row[:9])) for row in lines]
    times=[row[1] for row in rows]
    if any(y[0]-x[0]!=1 or not 0<y[1]-x[1]<=50000 for x,y in zip(rows,rows[1:])):
        raise ValueError('Timing or sequence discontinuity')
    log=[dict(item.split('=') for item in l.split()[1:]) for l in base.with_suffix('.events.txt').read_text().splitlines() if l.strip()]
    events=[(int(e['update_us']),int(e['ticks'])) for e in log if e['tilt' if tilt else 'pan'] in ('step','back')]
    assert [p for _,p in events]==[1520-delta,1520]*3
    start=events[0][0]
    end=events[-1][0]+1500000
    assert end<times[-1] and end<int(log[-1]['update_us']) and log[-1]['ticks']=='0'
    if tilt:
        axis=[0,0,1]
    else:
        off=(.012227731452618407,.005929872381221446,.14292992601087634)
        scale=(1.0105229481809646,1.0060249608620373,1.0097266999308565)
        a=[(mean(row[j+2] for row in rows if row[1]-times[0]<2000000)/16384-off[j])*scale[j] for j in range(3)]
        axis=[x/hypot(*a) for x in a]
    raw=[sum(u*v for u,v in zip(axis,row[5:8]))/131 for row in rows]
    # One pre-movement bias estimate for each entire sweep. No future samples.
    bias=mean(w for t,w in zip(times,raw) if start-1500000<=t<start-30000)
    rates=[w-bias for w in raw]
    obs=[0.]
    for i in range(1,len(times)):
        obs.append(obs[-1]+(rates[i-1]+rates[i])*(times[i]-times[i-1])/2e6)
    def at(t):
        from bisect import bisect_right
        i=bisect_right(times,t)-1
        d=t-times[i]
        return obs[i]+d*1e-6*(rates[i]+0.5*d*(rates[i+1]-rates[i])/(times[i+1]-times[i]))
    model_state=Axis(model,start)
    idx=0
    zero=at(start)
    result=[]
    for t,y in zip(times,obs):
        if not start<=t<=end:continue
        while idx<len(events) and events[idx][0]<=t:
            model_state.applied(*events[idx])
            idx+=1
        phat=model_state.advance(t)
        exact=analytical(model,events,t)
        result.append([t,(t-start)/1e6,events[idx-1][1],y-zero,phat,phat-(y-zero),phat-exact])
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['mcu_us','elapsed_s','ticks','imu_deg','estimate_deg','error_deg','numerical_difference_deg'])
        w.writerows(result)
    err=max(abs(q[-1]) for q in result)
    if err>1e-10:raise ArithmeticError('Discrete/analytic mismatch')
    diffs=[abs(at(t+1500000)-at(t)) for t,_ in events]
    rmse=lambda vals:sqrt(mean(v*v for v in vals))
    return dict(n=len(result),params=model,projected_bias_dps=bias,axis=axis,
                rmse_deg=rmse(q[5] for q in result),no_motion_rmse_deg=rmse(q[3] for q in result),
                max_numerical_difference_deg=err,end_imu_deg=at(end)-zero,
                end_prediction_deg=analytical(model,events,end),mean_absolute_move_deg=mean(diffs),
                step_relative_rmse_deg=rmse(q[5]-(analytical(model,events,t)-at(t)+zero) for t,_ in events for q in result if t<=q[0]<t+1500000))

if __name__=='__main__':
    results={name:run(name,path,model,delta) for name,path,model,delta in [
        ('pan50','new',PAN,50),('pan20','old',PAN,20),
        ('tilt20','tilt-pa7-supervised-20261227-213605',TILT,20)]}
    (OUT/'metrics.json').write_text(json.dumps(results,indent=2))
    for name,d in results.items():print(name,d)
