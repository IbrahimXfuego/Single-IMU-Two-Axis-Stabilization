"""Supervised continuous bounded dual-axis control; dry mode requires no signal leads."""
import argparse,csv,queue,threading,time
from pathlib import Path
from datetime import datetime
from verify import Reference,delta
from wide_map import wide_bounds
FIELDS="tag seq us ax ay az gx gy gz temp state used pan_mdeg tilt_mdeg mode pan_ticks tilt_ticks applied_us err_pan_mdeg err_tilt_mdeg fault calc_us model_pan_mdeg model_tilt_mdeg base_pan_mdeg base_tilt_mdeg lead_pan_mdeg lead_tilt_mdeg".split()
FAULTS={1:"observer fault",2:"acquisition/timing",3:"rate limit",4:"angle limit",5:"heartbeat timeout",6:"UART receive error",7:"unexpected command or not stationary",8:"PWM readback/timer",9:"center timeout",10:"extended controller update rejected"}
def parse(line):
    a=line.decode("ascii").strip().split(",")
    if len(a)!=len(FIELDS) or a[0]!="D2":raise ValueError("Unexpected row "+repr(line[:160]))
    return tuple(map(int,a[1:]))
def input_go(q):
    try:q.put(input("Wait until both motors are settled (or remain OFF in dry mode). Type GO: ").strip())
    except EOFError:q.put("")
def input_stop(q):
    try:
        answer=input("Type STOP then Enter to end the session: ").strip().upper()
        q.put(answer if answer=="STOP" else "CANCEL")
    except (EOFError,OSError):
        q.put("CANCEL")
def run(port,kind,dry,path):
    ref=Reference();prev=None;n=ready=gate_errors=boundary_cases=0;maxerr=0.;center_sent=go_sent=run_request_sent=False
    q=queue.Queue();stopq=queue.Queue();center_us=run_us=None;stop_sent_at=None
    last_width=None
    port.reset_input_buffer();port.write(b"R");deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        l=port.readline()
        if l.startswith(b"# error"):raise ValueError(l.decode().strip())
        if l.strip()==b"# dual_extended_v2=ready":break
    else:raise ValueError("Wrong firmware or board not reset")
    deadline=time.monotonic()+95
    with path.open("x",newline="") as f:
        w=csv.writer(f);w.writerow(FIELDS)
        while True:
            now=time.monotonic()
            if run_us is None and now>=deadline:raise ValueError("Startup timed out")
            if stop_sent_at is not None and now-stop_sent_at>=2:raise ValueError("STOP not confirmed")
            r=parse(port.readline());seq,us=r[:2]
            dt=0 if prev is None else (us-prev[1])%2**32
            if (prev is None and seq!=0) or (prev is not None and ((seq-prev[0])%2**32!=1 or not 0<dt<=50000)):raise ValueError("Timing/sequence fault")
            prev=(seq,us);w.writerow(["D2",*r]);n+=1
            if n%25==0:f.flush()
            state,gate,pan,tilt,mode,p,t,at,ep,et,fault,calc,qp,qt,bp,bt,lp,lt=r[9:]
            if mode in (2,5,6,7):
                model_p,model_t=(52001,56001) if mode==7 else (4501,11701)
                if abs(qp+bp-ep)>2 or abs(qt+bt-et)>2 or abs(lp)>1500 or abs(lt)>1500 or abs(qp)>model_p or abs(qt)>model_t:
                    raise ValueError("Model telemetry invariant")
            expected,g,rp,rt=ref.update(dt,r[2:9],gate)
            if state!=expected or gate not in (0,1) or calc<=0:raise ValueError("Estimator fault")
            if state:
                ready+=1;maxerr=max(maxerr,abs(delta(pan/1000,rp)),abs(tilt/1000-rt));gate_errors+=gate!=g
                if ref.boundary_reconciled:
                    boundary_cases+=1
                    print("Gravity precision boundary reconciled at seq",seq,flush=True)
                    if boundary_cases>max(1,ready*.01):raise ValueError("Excess gravity boundary cases")
                if maxerr>.05:raise ValueError("Estimator arithmetic mismatch")
            if mode==4 or fault:raise ValueError("MCU fault "+str(fault)+": "+FAULTS.get(fault,"unknown"))
            if mode not in (0,1,2,3,5,6,7):raise ValueError("Bad mode")
            if mode in (0,3):
                if p or t:raise ValueError("PWM not off")
            elif mode==7:
                if not wide_bounds(p,t):raise ValueError("Wide pulse/shared envelope")
            elif not(1450<=p<=1540 and 1420<=t<=1600):raise ValueError("Pulse bounds")
            if mode in (1,2) and (p,t)!=(1495,1510):raise ValueError("Fixed center mismatch")
            if mode in (5,6,7) and last_width is not None and (abs(p-last_width[0])>6 or abs(t-last_width[1])>6):raise ValueError("Slew exceeded")
            last_width=(p,t) if mode in (1,2,5,6,7) else None
            if mode==3:
                if run_us is None or stop_sent_at is None:raise ValueError("Unexpected stop")
                print("OFF confirmed. CUT BOTH MOTOR SUPPLIES NOW.",flush=True)
                print("Samples",n,"max arithmetic error deg",maxerr,"gravity gate mismatches",gate_errors,"precision boundary cases",boundary_cases)
                if gate_errors>max(1,ready*.01):raise ValueError("Gate mismatch")
                return
            cmd=None
            if mode==0 and ready>=35 and not center_sent:
                cmd=b"C";center_sent=True
            elif mode==1:
                if center_us is None:
                    center_us=us
                    print("CENTER CONFIRMED. "+("KEEP BOTH MOTORS OFF." if dry else "Power one servo, check steady, then the other; cutoff reachable."),flush=True)
                    threading.Thread(target=input_go,args=(q,),daemon=True).start()
                if not go_sent:
                    try:ans=q.get_nowait()
                    except queue.Empty:ans=None
                    if ans is not None:
                        if ans!="GO":raise ValueError("Cancelled")
                        go_sent=True
                if go_sent and not run_request_sent:
                    cmd={"fixed":b"F","feedback":b"L","predict":b"P","wide":b"W"}[kind]
                    run_request_sent=True
                    print("GO approved; waiting for stationary reference.",flush=True)
                elif seq%4==0:cmd=b"K"
            elif mode in (2,5,6,7):
                if mode!={"fixed":2,"feedback":5,"predict":6,"wide":7}[kind]:raise ValueError("Wrong running mode")
                if run_us is None:
                    run_us=us
                    print("RUNNING continuously. "+("Wide dry: small brief changes only; no motors." if kind=="wide" and dry else "Use supervised slow disturbances; STOP ends the session."),flush=True)
                    threading.Thread(target=input_stop,args=(stopq,),daemon=True).start()
                if stop_sent_at is None:
                    try:answer=stopq.get_nowait()
                    except queue.Empty:answer=None
                    if answer is not None:
                        if answer!="STOP":print("Input cancelled; stopping.",flush=True)
                        cmd=b"S";stop_sent_at=time.monotonic()
                    elif seq%4==0:cmd=b"K"
            if cmd:port.write(cmd)
def completed_capture(path,active_mode):
    try:
        with path.open(newline="") as f:rows=list(csv.DictReader(f))
        if not rows or any(int(r["fault"]) for r in rows):return False
        if tuple(int(rows[-1][k]) for k in ("mode","pan_ticks","tilt_ticks"))!=(3,0,0):return False
        active=[r for r in rows if int(r["mode"])==active_mode]
        if len(active)<2:return False
        if ((int(active[-1]["us"])-int(active[0]["us"]))%2**32)<15000000:return False
        if active_mode==7 and not all(wide_bounds(int(r["pan_ticks"]),int(r["tilt_ticks"])) for r in active):return False
        return True
    except (OSError,ValueError,KeyError):return False

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("port");p.add_argument("mode",choices=["fixed","feedback","predict","wide"]);p.add_argument("--dry",action="store_true");p.add_argument("--commission",action="store_true",help="Explicit permission for unvalidated extended powered commissioning")
    a=p.parse_args()
    if a.mode=="wide" and not a.dry and not a.commission:
        p.error("wide powered commissioning requires --commission after reviewed dry and local powered tests")
    folder=Path(__file__).resolve().parent/"captures"
    if a.mode=="wide" and not a.dry:
        checks=(("extended-v2-wide-dry-*.csv",7),("extended-predict-loaded-*.csv",6))
        for pattern,active_mode in checks:
            if not any(completed_capture(f,active_mode) for f in folder.glob(pattern)):
                p.error("Missing completed >=15 s "+pattern+" check. Review physical results before commissioning.")
    print("Both supplies OFF before starting. "+("Both signal leads physically unplugged for DRY." if a.dry else "Verify fixture, common ground, clearances and cutoff."))
    if input("Type READY to confirm: ").strip()!="READY":return
    if not a.dry and input("After verified continuous dry check and previous powered baseline, type VERIFIED: ").strip()!="VERIFIED":return
    if a.mode=="wide" and not a.dry:
        if input("Reviewed wide dry and local powered results; verify neutral, clearance and cutoff. Type COMMISSION: ").strip()!="COMMISSION":return
    import serial
    folder.mkdir(exist_ok=True)
    dest=folder/(("extended-v2-" if a.mode=="wide" else "extended-")+a.mode+("-dry-" if a.dry else "-loaded-")+datetime.now().strftime("%Y%m%d-%H%M%S")+".csv")
    print("Saving",dest)
    with serial.Serial(a.port,115200,timeout=1,write_timeout=.3) as port:
        try:run(port,a.mode,a.dry,dest)
        finally:
            try:port.write(b"S")
            except (serial.SerialException,OSError):pass
            print("Cut BOTH motor supplies now. PWM off is not power isolation.",flush=True)
if __name__=="__main__":main()
