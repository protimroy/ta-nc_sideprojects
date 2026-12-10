import unittest
from dram_device import DeviceDRAM, decode_mr
from dram_pins import Command
from dram_core import TimingViolation, UnsupportedOperation
from test_dram_data import activate, until

def issue(d,cycle,cmd,bank=None,address=None):
    until(d,2*cycle-1)
    return d.step(cmd,bank,address)

class DeviceTests(unittest.TestCase):
    def test_mr(self):
        d=DeviceDRAM()
        d.memory.write(0,0,0,9)
        d.step(Command.LM,0,0x44b) # BL8, CL4, interleave, WR3
        self.assertEqual((d.mode.bl,d.mode.cl,d.mode.interleaved,d.wr),(8,4,True,3))
        issue(d,2,Command.ACT,0,0)
        self.assertEqual(d.memory.read(0,0,0),9)

    def test_mrd(self):
        d=DeviceDRAM();d.step(Command.LM,0,0x432)
        with self.assertRaisesRegex(TimingViolation,"tMRD"):issue(d,1,Command.ACT,0,0)

    def test_bad_mode(self):
        for a in (0,0x452,0x432|128,0x232):
            with self.assertRaises(UnsupportedOperation):decode_mr(a)
        d=DeviceDRAM()
        with self.assertRaises(UnsupportedOperation):d.step(Command.LM,1,8)

    def test_lm_open_bank(self):
        d=DeviceDRAM();activate(d)
        with self.assertRaisesRegex(TimingViolation,"LM requires"):d.step(Command.LM,0,0x432)

    def test_refresh_boundary(self):
        d=DeviceDRAM();d.memory.write(0,0,0,13);d.step(Command.REF)
        issue(d,15,Command.REF)
        self.assertEqual(d.refresh_count,2)
        self.assertEqual(d.last_refresh,15)
        self.assertEqual(d.memory.read(0,0,0),13)
        issue(d,30,Command.ACT,0,0)

    def test_refresh_too_early(self):
        d=DeviceDRAM();d.step(Command.REF)
        with self.assertRaisesRegex(TimingViolation,"tRFC"):issue(d,14,Command.ACT,0,0)

    def test_refresh_open_bank(self):
        d=DeviceDRAM();activate(d)
        with self.assertRaisesRegex(TimingViolation,"REF requires"):d.step(Command.REF)

    def test_dll_lock(self):
        d=DeviceDRAM();d.step(Command.LM,0,0x532)
        issue(d,2,Command.ACT,0,0)
        with self.assertRaisesRegex(TimingViolation,"DLL lock"):issue(d,199,Command.READ,0,0)
        d=DeviceDRAM();d.step(Command.LM,0,0x532)
        issue(d,2,Command.ACT,0,0);issue(d,200,Command.READ,0,0)

    def test_read_auto_precharge(self):
        d=DeviceDRAM();activate(d);d.step(Command.READ,0,1024)
        self.assertEqual(d.pending_pre[0],8)
        until(d,14);self.assertEqual(d.banks[0].row,7)
        until(d,16);self.assertIsNone(d.banks[0].row)
        self.assertEqual(d.banks[0].ready_at,11)
        issue(d,11,Command.ACT,0,8)

    def test_write_auto_precharge(self):
        d=DeviceDRAM();activate(d);d.step(Command.WRITE,0,1024|1)
        until(d,8);d.step(dqs=0,dqs_n=1)
        for i,v in enumerate([1,2,3,4]):
            d.step(dq=v,dqs=1-i%2,dqs_n=i%2)
        self.assertEqual(d.pending_pre[0],10)
        until(d,20);self.assertIsNone(d.banks[0].row)
        issue(d,13,Command.ACT,0,7)
        self.assertEqual([d.memory.read(0,7,c) for c in [1,2,3,0]],[1,2,3,4])
