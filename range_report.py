"""Offline summary of completed hold plateaus, including truncated/faulted captures.

A settled checkpoint in an interrupted run is evidence of the reported angle,
not a successful overall test or an independently measured joint angle.
"""
import argparse,csv,hashlib,itertools,json,statistics
from pathlib import Path

def report(path):
    with path.open(newline="") as f:
        rows=list(csv.DictReader(f))
    if not rows: raise ValueError("empty capture")
    axis="tilt" if path.name.startswith("tilt") else "pan"
    other="pan" if axis=="tilt" else "tilt"
    if any(int(r[other+"_ticks"]) for r in rows):
        raise ValueError("other axis active")
    continuity=all((int(b["seq"])-int(a["seq"]))%2**32==1 and
                   0<(int(b["us"])-int(a["us"]))%2**32<=50000
                   for a,b in zip(rows,rows[1:]))
    checkpoints=[]
    for width,group in itertools.groupby(rows,key=lambda r:int(r[axis+"_ticks"])):
        h=[r for r in group if r["mode"]=="9" and r["fault"]=="0"]
        if not width or len(h)<15: continue
        h=h[-15:]
        a=[int(r["err_"+axis+"_mdeg"])/1000 for r in h]
        b=[int(r["err_"+other+"_mdeg"])/1000 for r in h]
        checkpoints.append(dict(ticks=width,estimate_deg=statistics.mean(a),
                                sd_deg=statistics.pstdev(a),cross_axis_deg=statistics.mean(b),samples=len(h)))
    last=rows[-1]
    applied=next((r for r in reversed(rows) if int(r[axis+"_ticks"])),None)
    end={k:int(last[k]) for k in ("seq","mode","fault","pan_ticks","tilt_ticks","err_pan_mdeg","err_tilt_mdeg")}
    return dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),axis=axis,
                samples=len(rows),continuous_samples=continuity,checkpoints=checkpoints,
                ended_with_confirmed_off=last["mode"]=="3" and last["fault"]=="0" and last["pan_ticks"]==last["tilt_ticks"]=="0",
                last=end,last_nonzero_ticks=int(applied[axis+"_ticks"]) if applied else None)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",nargs="?",type=Path,default=Path(__file__).parent/"evidence/raw")
    a=p.parse_args()
    paths=sorted(x for x in a.folder.glob("*loaded*.csv") if "pan175" not in x.name and "tilt200" not in x.name)
    print(json.dumps([report(x) for x in paths],indent=2))
if __name__=="__main__":main()
