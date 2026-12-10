import unittest
from dram_data import DataDRAM, Mode, burst_columns
from dram_core import TimingViolation, UnsupportedOperation, X
from dram_pins import Command, BALLS

def until(d,half):
    while d.half<half:
        d.step()

def activate(d):
    d.step(Command.ACT,0,7); until(d,5)

def write_burst(d,values,mask=()):
    # WRITE at half 6, WL=2 => preamble 9, beats 10 onward
    d.step(Command.WRITE,0,1)
    until(d,8)
    d.step(dqs=0,dqs_n=1)
    for i,v in enumerate(values):
        d.step(dq=v,dqs=1-i%2,dqs_n=i%2,dm=int(i in mask))

class DataTests(unittest.TestCase):
    def test_table4(self):
        seq4=[[0,1,2,3],[1,2,3,0],[2,3,0,1],[3,0,1,2]]
        seq8=[[0,1,2,3,4,5,6,7],[1,2,3,0,5,6,7,4],[2,3,0,1,6,7,4,5],[3,0,1,2,7,4,5,6],[4,5,6,7,0,1,2,3],[5,6,7,4,1,2,3,0],[6,7,4,5,2,3,0,1],[7,4,5,6,3,0,1,2]]
        for length,table in [(4,seq4),(8,seq8)]:
            for c in range(length):
                self.assertEqual(burst_columns(c,length),table[c])
                self.assertEqual(burst_columns(c,length,True),[c^i for i in range(length)])
        self.assertEqual(burst_columns(2047,8),[2047,2044,2045,2046,2043,2040,2041,2042])

    def test_roundtrip_bl4(self):
        d=DataDRAM();activate(d);write_burst(d,[1,2,3,4])
        until(d,17);d.step(Command.READ,0,1) # cycle 9, tWTR boundary
        until(d,21)
        self.assertEqual(d.step().dqs,0);self.assertEqual(d.step().dqs,0)
        out=[d.step() for _ in range(4)]
        self.assertEqual([o.half for o in out],[24,25,26,27])
        self.assertEqual([o.dq for o in out],[1,2,3,4])
        self.assertEqual([o.dqs for o in out],[1,0,1,0])
        self.assertIsNone(d.step().dq)

    def test_bl8_interleaved_mask(self):
        d=DataDRAM(mode=Mode(bl=8,interleaved=True));activate(d)
        d.memory.write(0,7,0,12)
        write_burst(d,list(range(8)),mask=(1,))
        until(d,21);d.step(Command.READ,0,1)
        until(d,27);out=[d.step() for _ in range(8)]
        self.assertEqual([o.dq for o in out],[0,12,2,3,4,5,6,7])

    def test_unknown_not_z(self):
        d=DataDRAM();activate(d);d.step(Command.READ,0,0)
        until(d,11);self.assertIs(d.step().dq,X)

    def test_wtr(self):
        d=DataDRAM();activate(d);write_burst(d,[1]*4)
        until(d,15)
        with self.assertRaisesRegex(TimingViolation,"tWTR"):d.step(Command.READ,0,1)

    def test_wr(self):
        d=DataDRAM();activate(d);write_burst(d,[1]*4)
        until(d,17)
        with self.assertRaisesRegex(TimingViolation,"recovery"):d.step(Command.PRE,0,0)

    def test_strobe_fail_stop(self):
        d=DataDRAM();activate(d);d.step(Command.WRITE,0,1);until(d,8)
        with self.assertRaises(ValueError):d.step()
        with self.assertRaises(TimingViolation):d.step()

    def test_contention(self):
        d=DataDRAM();activate(d);d.step(Command.READ,0,1);until(d,9)
        with self.assertRaisesRegex(TimingViolation,"host drives"):d.step(dq=0)

    def test_deferred_auto_precharge(self):
        d=DataDRAM();activate(d)
        with self.assertRaises(UnsupportedOperation):d.step(Command.READ,0,1024)

    def test_pin_read(self):
        d=DataDRAM()
        def edge(cmd=None):
            rising=(d.half+1)%2==0
            p={BALLS["CK"]:int(rising),BALLS["CK#"]:int(not rising)}
            if rising:
                p.update({BALLS["CKE"]:1,BALLS["CS#"]:1})
                if cmd is not None:
                    p.update({BALLS["CS#"]:0,BALLS["RAS#"]:cmd[0],BALLS["CAS#"]:cmd[1],BALLS["WE#"]:cmd[2]})
                    for i in range(13):p[BALLS[f"A{i}"]]=0
                    for i in range(2):p[BALLS[f"BA{i}"]]=0
            return d.step_balls(p)
        edge((0,1,1))
        for _ in range(5):edge()
        d.memory.write(0,0,0,13)
        edge((1,0,1))
        for _ in range(5):edge()
        out=edge()
        self.assertEqual([out[BALLS[f"DQ{i}"]] for i in range(4)],[1,0,1,1])
        self.assertEqual(out[BALLS["DQS"]],1)
