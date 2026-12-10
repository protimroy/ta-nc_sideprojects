# Timing Lab — inverse WaveDrom and DDR2 simulator

## Attribution

**Original problem formulations:** Thomas Dybdahl Ahle (Normal Computing), who published the two challenges in [thomasnormal/projects — projects.md](https://github.com/thomasnormal/projects/blob/main/projects.md).

**Solutions, implementations, experiments and technical write-up:** Protim Roy, with AI-assisted development, in the Timing Lab project. All reported benchmark results are from this contribution, not from Thomas Ahle or Normal Computing. No affiliation, review or endorsement of the solutions is implied.

[Upstream contribution (PR #1)](https://github.com/thomasnormal/projects/pull/1) · [Interactive portfolio](https://www.protimroy.com/timing-lab/).

## Solutions and evidence

- **P1 — Inverse WaveDrom:** deterministic geometry, OCR hypotheses and renderer verification. Frozen same-generator acceptance: 100/100 exact canonical and pixel-perfect matches; zero false matches. [Evidence](https://github.com/protimroy/ta-nc_sideprojects/actions/runs/48474696327).
- **P2 — DDR2 simulator:** datasheet-derived pin decoder, bank state machine and nominal half-cycle scheduling. 43 unit tests and 64/64 traces; 768/768 read words. [Evidence](https://github.com/protimroy/ta-nc_sideprojects/actions/runs/48477850324).

These are scoped evaluations, not arbitrary-image generalization or full DDR2 compliance. The public P1 demo is a recorded verification replay; native live inversion runs locally. P2 runs live in the browser.

See the [integrated implementation branch](https://github.com/protimroy/ta-nc_sideprojects/tree/release/interactive-demos) and [technical write-up](https://github.com/protimroy/ta-nc_sideprojects/blob/release/interactive-demos/SOLUTIONS.md). The complete implementation has not been merged into this default branch.
