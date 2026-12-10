import unittest
from dram_core import DRAM, SparseMemory, X, TimingViolation, UnsupportedOperation
from dram_pins import Command

class BankTests(unittest.TestCase):
    def test_activate_and_column_boundary(self):
        d=DRAM(); d.tick(Command.ACT,0,8191)
        self.assertEqual(d.state(0),"ACTIVATING")
        for _ in range(2):
            d.tick()
            with self.assertRaisesRegex(TimingViolation,"tRCD"): d.column_target(0,0)
        d.tick()
        self.assertEqual(d.state(0),"ACTIVE")
        self.assertEqual(d.column_target(0,0x800),(0,8191,1024))
    def test_precharge_and_reactivate(self):
        d=DRAM(); d.tick(Command.ACT,0,1)
        for _ in range(6): d.tick()
        with self.assertRaisesRegex(TimingViolation,"tRAS"): d.tick(Command.PRE,0,0)
        d.tick(Command.PRE,0,0)
        self.assertEqual(d.state(0),"PRECHARGING")
        with self.assertRaisesRegex(TimingViolation,"tRP"): d.tick(Command.ACT,0,2)
        d.tick()
        d.tick(Command.ACT,0,2)
        self.assertEqual(d.banks[0].row,2)
    def test_cross_bank_timing(self):
        d=DRAM(); d.tick(Command.ACT,0,10)
        with self.assertRaisesRegex(TimingViolation,"tRRD"): d.tick(Command.ACT,1,20)
        d.tick(Command.ACT,1,20)
        self.assertEqual([b.row for b in d.banks],[10,20,None,None])
    def test_precharge_all_atomic(self):
        d=DRAM(); d.tick(Command.ACT,0,10); d.tick(); d.tick(Command.ACT,1,20)
        for _ in range(5): d.tick()
        with self.assertRaisesRegex(TimingViolation,"tRAS"): d.tick(Command.PRE,None,1024)
        self.assertEqual([b.row for b in d.banks],[10,20,None,None])
        d.tick();d.tick(Command.PRE,None,1024)
        self.assertEqual([b.row for b in d.banks],[None]*4)
        self.assertEqual([b.ready_at for b in d.banks],[14]*4)
        for _ in range(3): d.tick()
        self.assertEqual(d.state(3),"PRECHARGING")
        d.tick();self.assertEqual(d.state(3),"IDLE")
    def test_reject_second_activate(self):
        d=DRAM();d.tick(Command.ACT,0,5)
        with self.assertRaises(TimingViolation):d.tick(Command.ACT,0,6)
        self.assertEqual(d.banks[0].row,5)
    def test_unimplemented_command_not_silent(self):
        d=DRAM()
        for c in (Command.READ,Command.WRITE,Command.REF,Command.LM):
            with self.assertRaises(UnsupportedOperation):d.tick(c,0,0)
    def test_physical_activation(self):
        from dram_pins import BALLS
        d=DRAM();p={v:0 for v in BALLS.values()}
        p.update({"E8":1,"F2":1,"G7":1,"F3":1,"G3":1,"H8":1})
        d.tick_balls(p);self.assertEqual(d.banks[2].row,1)

class MemoryTests(unittest.TestCase):
    def test_sparse_isolation(self):
        m=SparseMemory()
        self.assertIs(m.read(0,0,0),X)
        m.write(0,0,0,0);m.write(3,8191,2047,15)
        self.assertEqual(m.allocated_words,2)
        self.assertEqual(m.read(0,0,0),0)
        self.assertEqual(m.read(3,8191,2047),15)
        self.assertIs(m.read(1,0,0),X)
        self.assertIs(m.read(0,1,0),X)
        self.assertIs(m.read(0,0,1),X)
        m.write(0,0,0,7);self.assertEqual(m.allocated_words,2)
    def test_range_checks(self):
        m=SparseMemory()
        for a in [(4,0,0),(0,8192,0),(0,0,2048),(-1,0,0)]:
            with self.assertRaises(ValueError):m.read(*a)
        with self.assertRaises(ValueError):m.write(0,0,0,16)
