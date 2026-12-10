# Problem 2 — MT47H64M4BP-5E:B DDR2 simulator

Primary source: Micron 256Mb DDR2 SDRAM, Rev J, November 2005:
https://datasheet.octopart.com/MT47H64M4BP-5E:B-Micron-datasheet-43377.pdf

The assignment points to printed p9, which is the x16 package. This target is
the x4 60-ball package on printed p10, Figure 3. Table 1 on p1 specifies
4 banks, 8192 rows, 2048 columns, 4-bit words. A10 is not part of the
column address: physical A11 becomes column bit 10. Table 5, p30, defines
commands sampled on the rising CK edge with CKE high in the normal active
clock domain. p31-34 define legal bank transitions. p16-19 cover initialization,
p20-28 mode registers, p36 onward activation and data transactions.

## Architecture
Pin interface -> edge/command decoder -> state machine -> sparse memory ->
half-cycle event scheduler -> DQ/DQS outputs and violations. Use None for Z
and an explicit unknown sentinel for uninitialized memory; do not confuse them.
No learned model in the runtime. Any AI-generated assertions require manual
source traceability or independent reference comparison.

## Milestones
D00: logical/physical pin mapping, address mapping, truth table tests.
D01: four-bank state machine, sparse memory, timing configuration and violations.
D02: BL4/BL8 burst scheduling, DQS/DM, read/write latency, bus contention.
D03: mode registers, initialization, auto-precharge, refresh and power states.
D04: compare legal and illegal traces with datasheet timing diagrams and an
independent DDR2 behavioral model when licensing/access allow.
D05: JSONL pin trace CLI, documentation, waveform export and reproducible tests.

MVP is digital functional/cycle-timed behavior, not analog SPICE, electrical
signal integrity, voltage/thermal simulation, or universal DDR2 compliance.
D00 intentionally rejects CKE transitions and unsupported commands instead
of silently treating them as normal traffic. Timing constants beyond p1
must be audited against the exact speed-grade tables before use.

Acceptance: all supported commands and pin mappings tested, data transfers
and timing violations verified against independent expected traces, limitations
explicit. No claim of full-device fidelity until all required modes verified.

## Running the simulator

Python 3.12, standard library only. From the repository root:

    python -m unittest discover -s problem2 -v
    python problem2/simulator.py --initialized problem2/fixtures/write_read.jsonl

For cold start, omit --initialized and supply every half-cycle from stable
power and clock. Input is one JSON object per 2.5 ns half-cycle, keyed by
physical ball (E8=CK, F8=CK#, F2=CKE, G8=CS#). Clock must alternate,
beginning with a rising edge. DQ/DQS omitted or null means host releases
the pin. Output includes device-driven DQ/DQS, sample time, phase, sleep
state; null means high impedance, "X" uninitialized data. Failures emit
a JSON error and exit nonzero. This is not a resolved electrical bus.

The reference trace demonstrates ACT, WRITE A/5/F/0, READ, and device
outputs on half-cycles 24–27. See VALIDATION.md for trace provenance.

## Current scope and exclusions

D00–D03b passed 40 unit tests on Actions run 48476808588.
CLI and literal trace tests added subsequently; see latest CI for results.
Conservative digital subset: fixed 5 ns clock, AL=0, CL3/4, BL4/8,
default extended mode with differential DQS, no ODT. Only nominal
half-cycle strobe samples, no sub-cycle setup/hold, electrical power
ramp, termination, analog OCD, voltage or retention decay. Sleep
requires continuous clock samples; entry during ongoing operations and
burst interruption/overlap are not supported. Cold startup implements a
strict documented sequence, not all legal variants. Refresh scheduling
debt and maximum timing bounds are not comprehensively enforced.
Independent external HDL/hardware equivalence is not established.
Do not use as a DDR2 compliance oracle.
