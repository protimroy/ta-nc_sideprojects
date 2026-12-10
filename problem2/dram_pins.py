"""D00: digital pin and normal-clock command decoding, Micron Rev J pp1,10,30."""
from enum import Enum

BANKS = 4
ROWS = 8192
COLUMNS = 2048
DQ_WIDTH = 4
# Named digital signals -> package ball, Figure 3 (x4 variant).
BALLS = {
    "CK": "E8", "CK#": "F8", "CKE": "F2", "CS#": "G8",
    "RAS#": "F7", "CAS#": "G7", "WE#": "F3", "ODT": "F9",
    "BA0": "G2", "BA1": "G3", "A0": "H8", "A1": "H3",
    "A2": "H7", "A3": "J2", "A4": "J8", "A5": "J3",
    "A6": "J7", "A7": "K2", "A8": "K8", "A9": "K3",
    "A10": "H2", "A11": "K7", "A12": "L2",
    "DQ0": "C8", "DQ1": "C2", "DQ2": "D7", "DQ3": "D3",
    "DQS": "B7", "DQS#": "A8", "DM": "B3",
}

class Command(Enum):
    DESELECT = "DESELECT"
    NOP = "NOP"
    ACT = "ACT"
    READ = "READ"
    WRITE = "WRITE"
    PRE = "PRE"
    REF = "REF"
    LM = "LM"

class UnsupportedCommand(ValueError):
    pass

def bit(value):
    if type(value) not in (int, bool) or value not in (0, 1):
        raise ValueError("expected defined digital bit")
    return int(value)

def decode(cs_n, ras_n, cas_n, we_n, *, cke=1, previous_cke=1):
    """Decode a rising CK edge only; CKE-low modes deferred to D03."""
    if bit(cke) != 1 or bit(previous_cke) != 1:
        raise UnsupportedCommand("CKE transition/low mode not implemented")
    if bit(cs_n):
        return Command.DESELECT
    key = (bit(ras_n), bit(cas_n), bit(we_n))
    table = {
        (0, 0, 0): Command.LM,
        (0, 0, 1): Command.REF,
        (0, 1, 0): Command.PRE,
        (0, 1, 1): Command.ACT,
        (1, 0, 0): Command.WRITE,
        (1, 0, 1): Command.READ,
        (1, 1, 1): Command.NOP,
    }
    if key not in table:
        raise UnsupportedCommand("reserved/unsupported command")
    return table[key]

def packed(pins, prefix, width):
    return sum(bit(pins[f"{prefix}{i}"]) << i for i in range(width))

def row_address(a):
    if type(a) is not int or not 0 <= a < (1 << 13):
        raise ValueError("invalid address bus")
    return a

def column_address(a):
    a = row_address(a)
    return (a & 0x3ff) | ((a >> 11 & 1) << 10)

def auto_precharge(a):
    return bool(row_address(a) & (1 << 10))

def decode_balls(balls, *, previous_cke=1):
    """Translate physical ball levels at a caller-supplied rising edge."""
    pins = {name: balls[ball] for name, ball in BALLS.items() if ball in balls}
    if bit(pins["CK"]) != 1 or bit(pins["CK#"]) != 0:
        raise ValueError("expected sampled positive differential CK edge")
    cmd = decode(pins["CS#"], pins.get("RAS#"), pins.get("CAS#"),
                 pins.get("WE#"), cke=pins["CKE"], previous_cke=previous_cke)
    if cmd in (Command.DESELECT, Command.NOP, Command.REF):
        return cmd, None, None
    a = packed(pins, "A", 13)
    if cmd is Command.PRE and auto_precharge(a):
        return cmd, None, a
    return cmd, packed(pins, "BA", 2), a
