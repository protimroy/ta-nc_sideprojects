"""D01: bank lifecycle and sparse backing store; no DQ transfer scheduling.
Micron 256Mb DDR2 Rev J, pp35-36 and Table 48 p119, -5E x4, tCK=5ns.
Assume initialized, AL=0, normal clock domain.
"""
from dataclasses import dataclass
from enum import Enum
from dram_pins import BANKS, ROWS, COLUMNS, Command, row_address, column_address, auto_precharge, decode_balls

class TimingViolation(ValueError):
    pass

class UnsupportedOperation(NotImplementedError):
    pass

class Unknown(Enum):
    X = "X"

X = Unknown.X

@dataclass(frozen=True)
class Timing:
    # Cycles, ceil(ns / 5ns); tRPA = tRP + 1 CK.
    tRCD: int = 3
    tRP: int = 3
    tRC: int = 11
    tRAS: int = 8
    tRRD: int = 2
    tFAW: int = 8
    tRPA: int = 4

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in vars(self).values()):
            raise ValueError("timings must be positive integer cycles")

@dataclass
class Bank:
    row: int | None = None
    activated: int | None = None
    ready_at: int = 0

class SparseMemory:
    """4-bit words; unwritten locations are X, not zero or high impedance."""
    def __init__(self):
        self._words = {}

    @staticmethod
    def key(bank, row, col):
        if any(type(v) is not int or not 0 <= v < limit
               for v, limit in zip((bank,row,col),(BANKS,ROWS,COLUMNS))):
            raise ValueError("address outside device")
        return bank,row,col

    def read(self, bank, row, col):
        return self._words.get(self.key(bank,row,col), X)

    def write(self, bank, row, col, value):
        key = self.key(bank,row,col)
        if type(value) is not int or not 0 <= value < 16:
            raise ValueError("expected 4-bit word")
        self._words[key] = value

    @property
    def allocated_words(self):
        return len(self._words)

class DRAM:
    """Command-level stage. One sampled rising edge per tick.
    Failed commands leave bank/memory state unchanged but consume the edge.
    """
    def __init__(self, timing=Timing()):
        self.timing = timing
        self.cycle = -1
        self.banks = [Bank() for _ in range(BANKS)]
        self.memory = SparseMemory()
        self.activations = []

    def state(self, bank):
        b = self._bank(bank)
        if b.row is None:
            return "PRECHARGING" if self.cycle < b.ready_at else "IDLE"
        return "ACTIVATING" if self.cycle < b.activated + self.timing.tRCD else "ACTIVE"

    def _bank(self, bank):
        if type(bank) is not int or not 0 <= bank < BANKS:
            raise ValueError("invalid bank")
        return self.banks[bank]

    def _activate(self, bank, address):
        b = self._bank(bank)
        row = row_address(address)
        t, now = self.timing, self.cycle
        if b.row is not None:
            raise TimingViolation("ACT requires closed bank")
        if now < b.ready_at:
            raise TimingViolation("tRP/tRPA")
        if b.activated is not None and now - b.activated < t.tRC:
            raise TimingViolation("tRC")
        recent = [(c,k) for c,k in self.activations if now-c < t.tFAW]
        if self.activations and self.activations[-1][1] != bank and now-self.activations[-1][0]<t.tRRD:
            raise TimingViolation("tRRD")
        if len(recent)>=4:
            raise TimingViolation("tFAW")
        b.row, b.activated = row, now
        self.activations = recent + [(now,bank)]

    def _precharge(self, bank, address):
        all_banks = auto_precharge(address)
        targets = self.banks if all_banks else [self._bank(bank)]
        now, t = self.cycle, self.timing
        # Validate all before changing any bank.
        for b in targets:
            if b.row is None and now < b.ready_at:
                raise TimingViolation("PRE during precharge")
            if b.row is not None and now-b.activated < t.tRAS:
                raise TimingViolation("tRAS")
        any_active = any(b.row is not None for b in targets)
        for b in targets:
            # PRE on an already idle bank is a NOP. PRE ALL conservatively
            # blocks all banks for tRPA when at least one was active.
            if b.row is not None or (all_banks and any_active):
                b.ready_at = now + (t.tRPA if all_banks else t.tRP)
                b.row = None

    def column_target(self, bank, address):
        """Pure address/activation check, not a READ or WRITE command."""
        b = self._bank(bank)
        col = column_address(address)
        if b.row is None:
            raise TimingViolation("column access requires open row")
        if self.cycle-b.activated < self.timing.tRCD:
            raise TimingViolation("tRCD")
        return bank,b.row,col

    def tick(self, cmd=Command.NOP, bank=None, address=None):
        self.cycle += 1
        if cmd in (Command.NOP, Command.DESELECT):
            return
        if cmd is Command.ACT:
            self._activate(bank,address)
        elif cmd is Command.PRE:
            self._precharge(bank,address)
        else:
            raise UnsupportedOperation(f"{cmd} requires D02/D03")

    def tick_balls(self, balls):
        cmd,bank,address=decode_balls(balls)
        return self.tick(cmd,bank,address)
