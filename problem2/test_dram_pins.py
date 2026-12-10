import unittest
from dram_pins import *

class PinsTest(unittest.TestCase):
    def test_truth_table(self):
        for key, expected in [
            ((0,0,0), Command.LM), ((0,0,1), Command.REF),
            ((0,1,0), Command.PRE), ((0,1,1), Command.ACT),
            ((1,0,0), Command.WRITE), ((1,0,1), Command.READ),
            ((1,1,1), Command.NOP),
        ]:
            with self.subTest(key=key):
                self.assertEqual(decode(0, *key), expected)
        self.assertEqual(decode(1, None, None, None), Command.DESELECT)
        with self.assertRaises(UnsupportedCommand):
            decode(0,1,1,0)
    def test_cke(self):
        with self.assertRaises(UnsupportedCommand):
            decode(0,0,0,1,cke=0)
        with self.assertRaises(UnsupportedCommand):
            decode(0,1,1,1,previous_cke=0)
    def test_address_mapping(self):
        self.assertEqual(row_address(8191),8191)
        self.assertEqual(column_address(0x800),1024)
        self.assertEqual(column_address(0x400),0)
        self.assertTrue(auto_precharge(0x400))
        for c in range(2048):
            a=(c & 1023)|((c>>10)<<11)
            self.assertEqual(column_address(a),c)
            self.assertEqual(column_address(a|1024),c)
        self.assertEqual(BANKS*ROWS*COLUMNS*DQ_WIDTH, 256*1024*1024)
    def test_physical_pins(self):
        self.assertEqual(len(set(BALLS.values())),len(BALLS))
        balls={ball:0 for ball in BALLS.values()}
        balls.update({"E8":1,"F2":1,"G7":1,"F3":1,"G3":1,"H8":1})
        self.assertEqual(decode_balls(balls),(Command.ACT,2,1))
        balls["G8"]=1
        self.assertEqual(decode_balls(balls),(Command.DESELECT,None,None))
    def test_invalid_bits(self):
        with self.assertRaises(ValueError):
            decode(0,0,2,1)
        with self.assertRaises(ValueError):
            row_address(8192)

if __name__ == "__main__":
    unittest.main()
