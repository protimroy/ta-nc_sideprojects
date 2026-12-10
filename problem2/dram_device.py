"""D03a: initialized normal-clock DDR2, mode registers, refresh, auto-precharge.
Micron Rev J Fig 8/10, pp20-25, Table 48 pp119-120. No cold-start or CKE-low
power states yet. Refresh preserves data; retention decay/debt not modeled.
"""
from dram_core import TimingViolation, UnsupportedOperation
from dram_data import DataDRAM, Mode
from dram_pins import Command, row_address, auto_precharge

TMRD = 2
TRFC = 15
DLL_LOCK = 200
TREFI = 1560  # nominal average commercial-temperature interval, not hard deadline

def decode_mr(address):
    a = row_address(address)
    bl = {2:4, 3:8}.get(a & 7)
    cl = (a >> 4) & 7
    wr = ((a >> 9) & 7) + 1
    if bl is None or cl not in (3,4) or wr not in (3,4,5,6):
        raise UnsupportedOperation("reserved or unsupported -5E MR fields")
    if a & ((1<<7)|(1<<12)):
        raise UnsupportedOperation("test mode or slow power-down not supported")
    return Mode(bl=bl,cl=cl,interleaved=bool(a & 8)),wr,bool(a & 256)

class DeviceDRAM(DataDRAM):
    """Preinitialized digital model. LM/REF enter through the same pin API.
    Auto-precharge uses internally scheduled bank transitions; captured read
    addresses remain valid while the data pipeline drains.
    """
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.command_at=0
        self.dll_read_at=0
        self.mr=None
        self.emr={1:0,2:0,3:0}
        self.wr=3
        self.refresh_count=0
        self.last_refresh=None
        self.pending_pre={}

    def _idle(self,now):
        return not self.events and not self.pending_pre and all(
            b.row is None and now>=b.ready_at for b in self.banks)

    def _load_mode(self,bank,address,now):
        if not self._idle(now):
            raise TimingViolation("LM requires idle banks and no bursts")
        a=row_address(address)
        if bank==0:
            mode,wr,reset=decode_mr(a)
            self.mode,self.wr,self.mr=mode,wr,a & ~256
            if reset:
                self.dll_read_at=now+DLL_LOCK
        elif bank in (1,2,3):
            # Only default extended mode: AL=0, DLL on, differential DQS,
            # ODT disabled, normal drive; reject unmodeled bits explicitly.
            if a!=0:
                raise UnsupportedOperation("non-default extended mode unsupported")
            self.emr[bank]=a
        else:
            raise ValueError("invalid mode register bank")
        self.command_at=now+TMRD

    def _refresh(self,now):
        if not self._idle(now):
            raise TimingViolation("REF requires all banks idle and no bursts")
        self.refresh_count+=1
        self.last_refresh=now
        self.command_at=now+TRFC

    def _schedule(self,cmd,bank,address):
        ap=auto_precharge(address)
        if bank in self.pending_pre:
            raise TimingViolation("bank awaiting auto-precharge")
        if cmd is Command.READ and self.cycle<self.dll_read_at:
            raise TimingViolation("DLL lock interval")
        super()._schedule(cmd,bank,address & ~1024)
        if ap:
            b=self.banks[bank]
            # MR WR applies to auto-precharge; explicit PRE retains tWR min.
            delay=self.pre_at[bank]+(self.wr-3 if cmd is Command.WRITE else 0)
            self.pending_pre[bank]=max(delay,b.activated+self.timing.tRAS)

    def _precharge(self,bank,address):
        targets=range(4) if auto_precharge(address) else [bank]
        if any(i in self.pending_pre for i in targets):
            raise UnsupportedOperation("explicit PRE during pending auto-precharge")
        super()._precharge(bank,address)

    def _advance_auto_precharge(self,now):
        for i,due in list(self.pending_pre.items()):
            if now>=due:
                b=self.banks[i]
                b.row=None
                b.ready_at=due+self.timing.tRP
                del self.pending_pre[i]

    def step(self,cmd=Command.NOP,bank=None,address=None,**pins):
        if self.failed:
            raise TimingViolation("trace stopped after previous error")
        if (self.half+1)%2==0:
            now=self.cycle+1
            try:
                self._advance_auto_precharge(now)
                if cmd not in (Command.NOP,Command.DESELECT):
                    if now<self.command_at:
                        raise TimingViolation("tMRD/tRFC command blackout")
                    if cmd is Command.LM:
                        self._load_mode(bank,address,now)
                        cmd=Command.NOP
                    elif cmd is Command.REF:
                        self._refresh(now)
                        cmd=Command.NOP
            except Exception:
                self.failed=True
                raise
        return super().step(cmd,bank,address,**pins)
