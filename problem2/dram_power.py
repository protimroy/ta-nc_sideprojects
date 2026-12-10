"""D03b: strict nominal startup and CKE state machine.
Micron Rev J pp16-19 Fig7, p66 Table11, pp120-121 Table48.
Stable supplies and clock from time zero are assumed. Clock continues in sleep.
Only a conservative sequence is accepted; no analog calibration or decay.
"""
from dram_device import DeviceDRAM, decode_mr
from dram_core import TimingViolation, UnsupportedOperation, X
from dram_pins import BALLS, Command, bit, decode_balls, auto_precharge

QUIET=(Command.NOP,Command.DESELECT)

class PinDRAM(DeviceDRAM):
    def __init__(self, *, initialized=False):
        super().__init__()
        self.phase="READY" if initialized else "POWER_WAIT"
        self.cke=1 if initialized else 0
        self.cke_since=-3 if initialized else 0
        self.init_at=40000 # 200us / 5ns
        self.init_refreshes=0
        self.sleep=None
        self.dummy_bank=None

    def _startup(self,cmd,bank,a,cke,now):
        p=self.phase
        if p=="POWER_WAIT":
            if cmd not in QUIET: raise TimingViolation("startup requires quiet commands")
            if cke:
                if now<40000: raise TimingViolation("200us power stabilization")
                self.phase="FIRST_PRE";self.init_at=now+80
            return cmd
        if not cke: raise TimingViolation("CKE must remain high during initialization")
        if cmd in QUIET: return cmd
        if now<self.init_at: raise TimingViolation("initialization wait interval")
        if p in ("FIRST_PRE","SECOND_PRE"):
            if cmd is not Command.PRE or not auto_precharge(a): raise TimingViolation("expected PRE ALL")
            self.phase="EMR2" if p=="FIRST_PRE" else "REFRESH"
            self.init_at=now+4
        elif p in ("EMR2","EMR3","EMR1"):
            expected={"EMR2":2,"EMR3":3,"EMR1":1}[p]
            if (cmd,bank,a)!=(Command.LM,expected,0): raise TimingViolation("expected default EMR")
            self.phase={"EMR2":"EMR3","EMR3":"EMR1","EMR1":"RESET"}[p]
        elif p=="RESET":
            if cmd is not Command.LM or bank!=0 or not decode_mr(a)[2]: raise TimingViolation("expected DLL reset")
            self.phase="SECOND_PRE"
        elif p=="REFRESH":
            if cmd is Command.REF:
                self.init_refreshes+=1
            elif cmd is Command.ACT and self.init_refreshes>=2:
                self.dummy_bank=bank;self.phase="DUMMY_WRITE"
            else: raise TimingViolation("expected at least two refreshes, then ACT")
        elif p=="DUMMY_WRITE":
            if cmd is not Command.WRITE or bank!=self.dummy_bank: raise TimingViolation("expected dummy WRITE")
            self.phase="DUMMY_CLOSE"
        elif p=="DUMMY_CLOSE":
            if cmd is Command.PRE and (bank==self.dummy_bank or auto_precharge(a)):
                self.phase="FINAL_MR"
            elif cmd is Command.LM and bank==0 and self._idle(now):
                self.phase="FINAL_MR"
                return self._startup(cmd,bank,a,cke,now)
            else: raise TimingViolation("close dummy row before final MR")
        elif p=="FINAL_MR":
            if cmd is not Command.LM or bank!=0 or decode_mr(a)[2]: raise TimingViolation("expected MR without DLL reset")
            self.phase="OCD_DEFAULT"
        elif p=="OCD_DEFAULT":
            if (cmd,bank,a)!=(Command.LM,1,0x380): raise TimingViolation("expected OCD default")
            if not self._idle(now): raise TimingViolation("OCD requires idle")
            if now<self.command_at: raise TimingViolation("tMRD")
            self.phase="OCD_EXIT";self.command_at=now+2
            return Command.NOP
        elif p=="OCD_EXIT":
            if (cmd,bank,a)!=(Command.LM,1,0): raise TimingViolation("expected OCD exit")
            self.phase="LOCK_WAIT"
        elif p=="LOCK_WAIT":
            if now<max(self.dll_read_at,self.command_at): raise TimingViolation("initial DLL lock")
            self.phase="READY"
        return cmd

    def _power(self,cmd,cke,now):
        if self.sleep is not None:
            if not cke: return Command.NOP
            if now-self.cke_since<3 or cmd not in QUIET: raise TimingViolation("invalid CKE exit")
            sr=self.sleep=="SELF_REFRESH"
            self.command_at=max(self.command_at,now+(17 if sr else 2))
            if sr: self.dll_read_at=max(self.dll_read_at,now+200)
            self.sleep=None
            return Command.NOP
        if cke: return cmd
        if now-self.cke_since<3: raise TimingViolation("tCKE high")
        if self.events or self.pending_pre or now<self.command_at or any(now<b.ready_at for b in self.banks) or any(now<t for t in self.pre_at):
            raise UnsupportedOperation("power entry while operation in progress not modeled")
        if cmd is Command.REF:
            if not self._idle(now): raise TimingViolation("self refresh requires all banks idle")
            self.sleep="SELF_REFRESH"
        elif cmd in QUIET:
            self.sleep="ACTIVE_POWER_DOWN" if any(b.row is not None for b in self.banks) else "PRECHARGE_POWER_DOWN"
        else: raise TimingViolation("invalid power-down entry")
        return Command.NOP

    def step(self,cmd=Command.NOP,bank=None,address=None,*,cke=None,**pins):
        if self.failed: raise TimingViolation("trace stopped after previous error")
        if (self.half+1)%2==0:
            now=self.cycle+1
            try:
                cke=self.cke if cke is None else bit(cke)
                if self.phase!="READY":
                    cmd=self._startup(cmd,bank,address,cke,now)
                else:
                    cmd=self._power(cmd,cke,now)
                if cke!=self.cke:self.cke_since=now
                self.cke=cke
            except Exception:
                self.failed=True;raise
        return super().step(cmd,bank,address,**pins)

    def step_balls(self,balls):
        try:
            rising=(self.half+1)%2==0
            if bit(balls["E8"])!=int(rising) or bit(balls["F8"])!=int(not rising):
                raise ValueError("clock must alternate")
            if bit(balls.get("F9",0)):
                raise UnsupportedOperation("ODT electrical behavior not modeled")
            cke=None
            if rising:
                cke=bit(balls["F2"])
                if not cke and (self.sleep is not None or self.phase=="POWER_WAIT"):
                    cmd,b,a=Command.NOP,None,None
                else:
                    cmd,b,a=decode_balls({**balls,"F2":1})
            else: cmd,b,a=Command.NOP,None,None
            bits=[balls.get(BALLS[f"DQ{i}"]) for i in range(4)]
            dq=None if all(v is None for v in bits) else sum(bit(v)<<i for i,v in enumerate(bits))
            out=self.step(cmd,b,a,cke=cke,dq=dq,dqs=balls.get("B7"),dqs_n=balls.get("A8"),dm=balls.get("B3",0))
            return {**{BALLS[f"DQ{i}"]:out.dq if out.dq in (None,X) else (out.dq>>i)&1 for i in range(4)},"B7":out.dqs,"A8":out.dqs_n}
        except Exception:
            self.failed=True;raise
