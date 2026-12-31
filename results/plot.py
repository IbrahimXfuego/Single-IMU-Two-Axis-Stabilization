from pathlib import Path
import csv,statistics as st,glob,math,json,itertools
r=[{k:int(v) for k,v in a.items() if k!='tag'} for a in csv.DictReader(open(Path(__file__).resolve().parents[1]/'evidence/trials/extended-v2-wide-loaded-20261231-134750.csv'))]
assert all(b['seq']==a['seq']+1 and b['us']>a['us'] for a,b in zip(r,r[1:]))
assert [k for k,g in itertools.groupby(a['mode'] for a in r)]==[0,1,7,3]
assert not any(a['fault'] for a in r) and r[-1]['pan_ticks']==r[-1]['tilt_ticks']==0
s=[a for a in r if a['mode']==7]
t=[(a['us']-s[0]['us'])/1e6 for a in s]
dt=[b-a for a,b in zip(t,t[1:])]
def series(k):return [a[k]/1000 for a in s]
def span(x):return [min(x),max(x)]
d=dict(rows=len(r),active=len(s),active_span_s=t[-1],mean_hz=len(dt)/t[-1],interval_s=span(dt),gravity_used=sum(a['used'] for a in s),max_calc_ms=max(series('calc_us')),median_calc_ms=st.median(series('calc_us')))
for axis in ('pan','tilt'):
 e=series('err_'+axis+'_mdeg');l=series('lead_'+axis+'_mdeg');p=[a[axis+'_ticks'] for a in s]
 d[axis]=dict(rms_deg=st.mean(v*v for v in e)**.5,range_deg=span(e),peak_s=t[max(range(len(e)),key=lambda i:abs(e[i]))],last_second_mean_deg=st.mean(v for u,v in zip(t,e) if u>=t[-1]-1),ticks=span(p),model_deg=span(series('model_'+axis+'_mdeg')),base_proxy_deg=span(series('base_'+axis+'_mdeg')),lead_at_cap=sum(abs(v)==1.5 for v in l),max_tick_step=max(abs(b-a) for a,b in zip(p,p[1:])))
open(Path(__file__).with_name('metrics.json'),'w').write(json.dumps(d,indent=2));print(d)

import matplotlib.pyplot as plt
fig,ax=plt.subplots(3,2,figsize=(13,8),sharex=True)
fig.subplots_adjust(left=.07,right=.97,bottom=.10,top=.81,hspace=.43,wspace=.18)
fig.text(.07,.933,'Two-axis stabilization  /  powered wide-mode trial',fontsize=21,weight='bold',color='#14283d')
fig.text(.07,.885,'31 Dec 2026    •    62.56 s active    •    24.47 Hz    •    1,532 active samples    •    STOP confirmed without a fault',fontsize=12)
for j,(axis,color,limit) in enumerate([('pan','#1864a4',8),('tilt','#007f70',14)]):
 for i,(key,title) in enumerate([('err','Payload error (°)'),('model','Estimated actuator angle (°)'),('lead','Predictive lead (°)')]):
  a=ax[i,j];y=series(key+'_'+axis+'_mdeg')
  a.grid(axis='y',alpha=.2);a.axhline(0,color='#acb7c0',lw=.8);a.plot(t,y,color=color,lw=1.5)
  a.set_title(axis.title()+'   /   '+title,loc='left',fontsize=11,weight='bold',color=color)
  a.spines[:].set_visible(False);a.set_xlim(0,63);a.tick_params(length=0,pad=5)
  if i==0:
   for v in (-limit,limit):a.axhline(v,color='#bd4a25',ls='--',lw=1)
   a.set_ylim(-limit*1.15,limit*1.15);a.plot(d[axis]['peak_s'],max(y),'o',color=color)
   a.text(.98,.76,'RMS %.2f°   •   Peak %.2f°'%(d[axis]['rms_deg'],max(y)),ha='right',transform=a.transAxes,fontsize=10,bbox=dict(facecolor='white',edgecolor='none',alpha=.9))
  if i==2:a.set_xlabel('Seconds from activation')
fig.text(.07,.018,'Dashed lines show tracking-error cutoffs. Actuator angles come from the command model. The single IMU measures the payload.',fontsize=10)
fig.savefig(Path(__file__).with_name('Wide_Trial.png'),dpi=180)
