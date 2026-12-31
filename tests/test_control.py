import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from threading import Event
from verify import Reference
from control import run

class Mock:
    def __init__(self, scenario="stop", base_us=0):
        self.r=Reference();self.i=0;self.mode=0;self.ready=False
        self.at=0;self.started=0;self.stop_at=None;self.heartbeats=0
        self.pending=None;self.pending_at=0;self.request_count=0;self.stopq=None;self.reader_ready=Event();self.scenario=scenario;self.base_us=base_us
    def reset_input_buffer(self):pass
    def write(self,b):
        if b==b"R":self.ready=True
        elif b==b"C":self.mode=1;self.at=(self.base_us+self.i*41000)%2**32
        elif b in (b"F",b"L",b"P",b"W"):
            self.request_count+=1
            if self.pending is not None or self.mode!=1:raise ValueError("Repeated GO")
            self.pending={b"F":2,b"L":5,b"P":6,b"W":7}[b];self.pending_at=self.i
        elif b==b"K":self.heartbeats+=1
        elif b==b"S":
            self.stop_at=self.i*41000
            self.mode=3;self.at=(self.base_us+self.stop_at)%2**32
        else:raise ValueError(b)
    def operator(self,q):
        self.stopq=q;self.reader_ready.set()
    def readline(self):
        if self.ready:self.ready=False;return b"# dual_extended_v2=ready\n"
        ts=self.i*41000
        if self.pending is not None and self.i-self.pending_at>=12:
            self.mode=self.pending;self.pending=None;self.started=ts
        if self.mode in (2,5,6,7) and ts-self.started>=122000000:
            if self.scenario=="fault":self.mode=4
            elif self.scenario=="unexpected":self.mode=3
            else:
                if not self.reader_ready.wait(2):raise RuntimeError("No STOP reader")
                self.stopq.put("STOP" if self.scenario=="stop" else "CANCEL")
        c=(-16200,1760,1000,207,145,-13,3100)
        state,used,p,t=self.r.update(41000 if self.i else 0,c)
        pw,tw=(1495,1510) if self.mode in (1,2,5,6,7) else (0,0)
        row=(self.i,(self.base_us+ts)%2**32,*c,state,used,round(p*1000),round(t*1000),self.mode,pw,tw,self.at,0,0,2 if self.mode==4 else 0,500,0,0,0,0,0,0)
        self.i+=1
        return ("D2,"+",".join(map(str,row))+"\n").encode()

class Host(unittest.TestCase):
    def check(self,mode,scenario="stop",base_us=0):
        port=Mock(scenario,base_us)
        # Simulate wall-clock time as samples advance; crosses former 95s host deadline.
        with tempfile.TemporaryDirectory() as d, patch("control.input_go",side_effect=lambda q:q.put("GO")), patch("control.input_stop",side_effect=port.operator), patch("control.time.monotonic",side_effect=lambda:port.i*.041):
            dest=Path(d)/"test.csv"
            if scenario in ("fault","unexpected"):
                with self.assertRaisesRegex(ValueError,"MCU fault" if scenario=="fault" else "Unexpected stop"):
                    run(port,mode,True,dest)
                return
            run(port,mode,True,dest)
            self.assertGreaterEqual(port.stop_at-port.started,122000000)
            self.assertGreater(port.heartbeats,500)
            self.assertEqual(port.request_count,1)
            with dest.open() as f:rows=list(csv.DictReader(f))
            self.assertEqual((rows[-1]["mode"],rows[-1]["pan_ticks"],rows[-1]["tilt_ticks"]),("3","0","0"))
    def test_all_modes(self):
        for mode in ("fixed","feedback","predict","wide"):
            with self.subTest(mode=mode):self.check(mode)
    def test_timer_wrap(self):self.check("predict",base_us=2**32-60000000)
    def test_cancel(self):self.check("predict","cancel")
    def test_fault_still_rejected(self):self.check("predict","fault")
    def test_unsolicited_stop(self):self.check("predict","unexpected")
if __name__=="__main__":unittest.main()
