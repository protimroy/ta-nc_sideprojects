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
