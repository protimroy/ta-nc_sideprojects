"""D02 nominal half-cycle data model, Micron Rev J Table 4, Figs 22–24, 36–41,
Table 48. Initialized device, AL=0, differential DQS enabled, no burst interruption.
None means Z (not driven); X means unknown data. Not an electrical model.
"""
from dataclasses import dataclass
from dram_core import DRAM, Timing, TimingViolation, UnsupportedOperation, X
from dram_pins import Command, BALLS, bit, decode_balls, auto_precharge, COLUMNS

def burst_columns(col, length, interleaved=False):
    if type(col) is not int or not 0 <= col < COLUMNS or length not in (4,8):
        raise ValueError("invalid burst")
    base, offset = col & ~(length-1), col & (length-1)
    if interleaved:
        return [base+(offset^i) for i in range(length)]
    # Four-word prefetch ordering, including sequential BL8.
    return [base+((offset+i)%4)+(((offset//4+i//4)% (length//4))*4)
            for i in range(length)]

@dataclass(frozen=True)
class Mode:
    bl: int = 4
    cl: int = 3
    interleaved: bool = False
    def __post_init__(self):
        if self.bl not in (4,8) or self.cl not in (3,4) or type(self.interleaved) is not bool:
            raise ValueError("unsupported initialized -5E mode")
    @property
    def wl(self):
        return self.cl-1

@dataclass(frozen=True)
class Event:
    read: bool
    strobe: int
    address: tuple | None = None

@dataclass(frozen=True)
class Output:
    half: int
    dq: int | object | None = None
    dqs: int | None = None
    dqs_n: int | None = None

class DataDRAM(DRAM):
    """Call step exactly once per half-cycle (first edge rising).
    Commands are sampled on even half indices. DQ/DQS are nominal samples;
    actual analog phase/setup/hold and strobe transition windows are not modeled.
    On a rejected edge this instance is fail-stop; start a new trace to recover.
    """
    def __init__(self, timing=Timing(), mode=Mode()):
        super().__init__(timing)
        self.mode=mode
        self.half=-1
        self.events={}
        self.pre_at=[0]*4
        self.read_at=0
        self.write_at=0
        self.cas_at=0
        self.failed=False

    def tick(self,*args,**kwargs):
        raise UnsupportedOperation("use step() for half-cycle model")

    def _precharge(self,bank,address):
        indices=range(4) if auto_precharge(address) else [bank]
        for i in indices:
            self._bank(i)
            if self.cycle<self.pre_at[i]:
                raise TimingViolation("read/precharge or write recovery")
        super()._precharge(bank,address)

    def _schedule(self,cmd,bank,address):
        if auto_precharge(address):
            raise UnsupportedOperation("auto-precharge deferred to D03")
        if self.cycle<self.cas_at:
            raise TimingViolation("tCCD")
        read=cmd is Command.READ
        if read and self.cycle<self.read_at:
            raise TimingViolation("tWTR")
        if not read and self.cycle<self.write_at:
            raise TimingViolation("READ-to-WRITE")
        b,r,c=self.column_target(bank,address)
        m=self.mode
        start=self.half+2*(m.cl if read else m.wl)
        # Nominal read preamble 1 CK, write preamble 0.5 CK.
        events={i:Event(read,0) for i in range(start-(2 if read else 1),start)}
        for j,col in enumerate(burst_columns(c,m.bl,m.interleaved)):
            events[start+j]=Event(read,1-j%2,(b,r,col))
        if any(i in self.events for i in events):
            raise UnsupportedOperation("overlapping/adjacent strobe bursts not supported")
        self.events.update(events)
        self.cas_at=self.cycle+2
        if read:
            # Fig 22/23: AL + BL/2 + max(ceil(tRTP/tCK),2) - 2.
            self.pre_at[b]=max(self.pre_at[b],self.cycle+m.bl//2)
            self.write_at=max(self.write_at,self.cycle+m.bl//2+2)
        else:
            end=self.cycle+m.wl+m.bl//2
            self.pre_at[b]=max(self.pre_at[b],end+3) # tWR 15ns
            self.read_at=max(self.read_at,end+2) # tWTR 10ns

    def step(self,cmd=Command.NOP,bank=None,address=None,*,dq=None,dqs=None,dqs_n=None,dm=0):
        if self.failed:
            raise TimingViolation("trace stopped after previous error")
        self.half+=1
        try:
            if self.half%2==0:
                if cmd in (Command.READ,Command.WRITE):
                    self.cycle+=1
                    self._schedule(cmd,bank,address)
                else:
                    super().tick(cmd,bank,address)
            elif cmd is not Command.NOP:
                raise ValueError("commands sampled only on rising CK")
            e=self.events.pop(self.half,None)
            if e is None:
                return Output(self.half)
            if e.read:
                if dq is not None or dqs is not None or dqs_n is not None:
                    raise TimingViolation("host drives read bus")
                value=None if e.address is None else self.memory.read(*e.address)
                return Output(self.half,value,e.strobe,1-e.strobe)
            if bit(dqs)!=e.strobe or bit(dqs_n)!=1-e.strobe:
                raise TimingViolation("invalid write DQS sample")
            if e.address is not None and not bit(dm):
                self.memory.write(*e.address,dq)
            return Output(self.half)
        except Exception:
            self.failed=True
            raise

    def step_balls(self,balls):
        """Sample physical balls on each edge; omitted/None DQ or DQS means Z.
        Differential CK must alternate. CKE low and mode changes are deferred.
        Return device-driven pins only (not resolved host bus).
        """
        expected=1 if (self.half+1)%2==0 else 0
        if bit(balls[BALLS["CK"]])!=expected or bit(balls[BALLS["CK#"]])!=1-expected:
            raise ValueError("clock must alternate")
        if expected:
            cmd,b,a=decode_balls(balls)
        else:
            cmd,b,a=Command.NOP,None,None
        bits=[balls.get(BALLS[f"DQ{i}"]) for i in range(4)]
        dq=None if all(x is None for x in bits) else sum(bit(x)<<i for i,x in enumerate(bits))
        out=self.step(cmd,b,a,dq=dq,dqs=balls.get(BALLS["DQS"]),
                      dqs_n=balls.get(BALLS["DQS#"]),dm=balls.get(BALLS["DM"],0))
        return {**{BALLS[f"DQ{i}"]:out.dq if out.dq in (None,X) else (out.dq>>i)&1
                   for i in range(4)}, BALLS["DQS"]:out.dqs,BALLS["DQS#"]:out.dqs_n}
