"""JSONL physical-ball trace interface for the scoped DDR2 model."""
import argparse
import json
import sys
from dram_power import PinDRAM
from dram_core import X
from dram_pins import BALLS

def run_trace(source, sink, *, initialized=False):
    device=PinDRAM(initialized=initialized)
    for line_no,line in enumerate(source,1):
        if not line.strip():continue
        try:
            pins=json.loads(line)
            if not isinstance(pins,dict):raise ValueError("expected pin object")
            unknown=set(pins)-set(BALLS.values())
            if unknown:raise ValueError(f"unsupported pin(s): {sorted(unknown)}")
            out=device.step_balls(pins)
            record={"half":device.half,"time_ns":device.half*2.5,
                    "pins":{k:"X" if v is X else v for k,v in out.items()},
                    "phase":device.phase,"sleep":device.sleep}
        except (ValueError, KeyError, TypeError, NotImplementedError) as exc:
            sink.write(json.dumps({"line":line_no,"error":str(exc),
                                   "type":type(exc).__name__})+"\n")
            return 1
        sink.write(json.dumps(record,separators=(",",":"))+"\n")
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace",nargs="?",default="-",help="JSONL path or stdin")
    p.add_argument("--initialized",action="store_true",help="assume completed startup")
    args=p.parse_args()
    if args.trace=="-":return run_trace(sys.stdin,sys.stdout,initialized=args.initialized)
    with open(args.trace,encoding="utf-8") as f:return run_trace(f,sys.stdout,initialized=args.initialized)

if __name__=="__main__":sys.exit(main())
