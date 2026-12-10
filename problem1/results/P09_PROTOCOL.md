# P09 — Frozen independent-seed acceptance evaluation

Algorithm freeze: commit 75157cce40cabcbb20da69865ee234cc5b783030.
Development smoke (GitHub Actions run 48472651738): 3/3 exact, 3/3 pixel-match,
12/12 names, 13/13 bus values, 12/12 waves, zero false pixel matches.
Initial OCR exact: 1/3. Latencies: 3613, 6399, 14393 ms.

Protocol: firstSeed=91001, n=100, seeds 91001–91100, same fixture generator
and renderer as P08. All 100 generated canonical targets are distinct and
none exactly overlaps the earlier 90001–90100 targets (checked before launch).
The solver sees only RGB image pixels, not seed or labels. No external VLM
candidates, no training, no test-set tuning.

Pass: >=95/100 canonical exact, >=95/100 pixel matched, >=99% exact waveform
rows, zero pixel-matched noncanonical outputs. Report field-level recall,
accuracy, search evaluations, median/p95/max latency and all failed cases.
Any exceptions count as failures; retain target denominators.

Scope: seed-disjoint controlled same-generator and same-renderer test, NOT
an independent template-family or real-world benchmark. Names share the same
small vocabulary and formatting as development, buses are two uppercase
hex digits, flat regular rows begin x, native hscale 1. Source code may not
be uniquely identifiable from rendered pixels; the zero-pixel gate is
candidate equivalence, not proof of global source uniqueness.

No algorithm changes after freeze. If the gate fails, preserve these results
as the frozen evaluation rather than tune and re-score on this set.
