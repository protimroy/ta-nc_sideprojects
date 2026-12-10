import unittest
from dram_power import PinDRAM
from dram_pins import Command as C
from dram_core import TimingViolation
from test_dram_data import until
from test_dram_device import issue

class PowerTests(unittest.TestCase):
    def test_full_startup(self):
        d=PinDRAM()
        until(d,79999)
        d.step(cke=1)
        for cy,cmd,b,a in [(40080,C.PRE,None,1024),(40084,C.LM,2,0),
            (40086,C.LM,3,0),(40088,C.LM,1,0),(40090,C.LM,0,0x532),
            (40092,C.PRE,None,1024),(40096,C.REF,None,None),(40111,C.REF,None,None),
            (40126,C.ACT,0,0),(40129,C.WRITE,0,0)]:
            issue(d,cy,cmd,b,a)
        until(d,80260)
        d.step(dqs=0,dqs_n=1)
        for i,v in enumerate([1,2,3,4]):d.step(dq=v,dqs=1-i%2,dqs_n=i%2)
        for cy,cmd,b,a in [(40136,C.PRE,0,0),(40139,C.LM,0,0x432),
            (40141,C.LM,1,0x380),(40143,C.LM,1,0),(40290,C.ACT,1,3)]:
            issue(d,cy,cmd,b,a)
        self.assertEqual(d.phase,"READY")
        self.assertEqual(d.memory.read(0,0,0),1)
    def test_early_start(self):
        d=PinDRAM()
        with self.assertRaisesRegex(TimingViolation,"200us"):d.step(cke=1)
    def test_powerdown(self):
        d=PinDRAM(initialized=True);d.step(cke=0)
        self.assertEqual(d.sleep,"PRECHARGE_POWER_DOWN")
        until(d,5);d.step(cke=1)
        issue(d,5,C.ACT,0,0)
        self.assertIsNone(d.sleep)
    def test_short_sleep(self):
        d=PinDRAM(initialized=True);d.step(cke=0);d.step()
        with self.assertRaisesRegex(TimingViolation,"CKE exit"):d.step(cke=1)
    def test_self_refresh(self):
        d=PinDRAM(initialized=True);d.memory.write(0,0,0,9);d.step(C.REF,cke=0)
        self.assertEqual(d.sleep,"SELF_REFRESH")
        until(d,5);d.step(cke=1)
        issue(d,20,C.ACT,0,0)
        self.assertEqual(d.memory.read(0,0,0),9)
        with self.assertRaisesRegex(TimingViolation,"DLL"):issue(d,202,C.READ,0,0)
    def test_pin_sleep(self):
        d=PinDRAM(initialized=True)
        self.assertEqual(set(d.step_balls({"E8":1,"F8":0,"F2":0,"G8":1}).values()),{None})
        self.assertEqual(d.sleep,"PRECHARGE_POWER_DOWN")
