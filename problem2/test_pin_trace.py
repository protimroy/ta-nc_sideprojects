import io
import json
import unittest
from pathlib import Path
from simulator import run_trace

class PinTraceTests(unittest.TestCase):
    def test_literal_datasheet_trace(self):
        # Fixed physical-ball inputs, no simulator helpers used to generate
        # the expected values. ACT@0, WRITE@3, WL2, READ@9, RL3, BL4.
        with (Path(__file__).parent/"fixtures"/"write_read.jsonl").open() as f:
            out=io.StringIO();self.assertEqual(run_trace(f,out,initialized=True),0)
        rows=[json.loads(s) for s in out.getvalue().splitlines()]
        self.assertEqual(len(rows),29)
        # DQ0,C8 / DQ1,C2 / DQ2,D7 / DQ3,D3. Values 0xA,5,F,0.
        for h,bits,strobe in [(24,[0,1,0,1],1),(25,[1,0,1,0],0),
                              (26,[1,1,1,1],1),(27,[0,0,0,0],0)]:
            p=rows[h]["pins"]
            self.assertEqual([p[k] for k in ("C8","C2","D7","D3")],bits)
            self.assertEqual((p["B7"],p["A8"]),(strobe,1-strobe))
        for h in list(range(22))+[28]:
            self.assertTrue(all(v is None for v in rows[h]["pins"].values()))
        for h in (22,23):
            self.assertEqual(rows[h]["pins"]["B7"],0)
            self.assertIsNone(rows[h]["pins"]["C8"])
        self.assertEqual(rows[24]["time_ns"],60)

    def test_cli_fails_closed(self):
        out=io.StringIO()
        self.assertEqual(run_trace(io.StringIO('{"E8":1,"F8":0,"F2":1,"G8":1}\n'),out),1)
        self.assertIn("200us",json.loads(out.getvalue())["error"])
    def test_unknown_pin(self):
        out=io.StringIO()
        self.assertEqual(run_trace(io.StringIO('{"bogus":1}\n'),out,initialized=True),1)
