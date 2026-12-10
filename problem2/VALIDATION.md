# Digital acceptance trace — P2
Primary reference: Micron Rev J 11/05, Fig 3 p10 (physical pins), Table 5 p30,
Table 48 pp119–121, read/write timing diagrams. Fixed 5 ns clock; initialized,
AL=0, CL3, WL2, BL4. No reference implementation calls in expected values.

Fixture: ACT bank0 row0 at CK0; WRITE at CK3; input words A,5,F,0
at half-cycles 10–13; READ at CK9; output words at half-cycles 24–27.
The expected data bits and strobe samples are literal test assertions.
The input trace is checked in and can be replayed via the CLI.

This is a manually specified reference trace, not differential validation
against Micron's HDL behavioral model or physical hardware. All results
must be reported with that limitation. Additional external-model validation
is still required for unrestricted DDR2 conformance.

## Frozen scoped acceptance, 2026-12-10
CI run: https://github.com/protimroy/ta-nc_sideprojects/actions/runs/48477850324
Commit: a89dae14fea8bae8945fc113c4da945ee3c35248
43/43 unit tests, 64/64 seeded black-box traces, 11,840 half-cycle samples,
768/768 read words. CLI replay and artifact upload passed.
Reproduce: python problem2/acceptance.py
Seeds 61000–61063, four banks, CL3/4, BL4/8, sequential/interleaved,
boundary/random columns, masked second write, precharge, refresh, reopen,
and readback. Oracle uses separate literal pin and burst tables.
No vendor-HDL equivalence claim: the historical exact-density model URL
was not retrievable in the source check. This benchmark is authored from
the same datasheet and does not establish all legal DDR2 behavior.
