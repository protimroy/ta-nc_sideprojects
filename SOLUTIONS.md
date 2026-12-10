# Timing Lab — two verified engineering solutions

## Attribution

**Original problem formulations:** Thomas Dybdahl Ahle (Normal Computing), who published the two challenges in [thomasnormal/projects — projects.md](https://github.com/thomasnormal/projects/blob/main/projects.md).

**Solutions, implementations, experiments and technical write-up:** Protim Roy, with AI-assisted development, in the Timing Lab project. All reported benchmark results are from this contribution, not from Thomas Ahle or Normal Computing. No affiliation, review or endorsement of the solutions is implied.

[Upstream contribution (PR #1)](https://github.com/thomasnormal/projects/pull/1) · [Interactive portfolio](https://www.protimroy.com/timing-lab/).

## Executive summary

The assignment asks for (1) a program that inverts WaveDrom timing diagrams, and (2) a Python program that simulates a specified DDR2 memory device from its datasheet. Both are primarily inverse/forward execution problems rather than tasks that require a learned runtime. We use deterministic geometry and renderer verification in P1, and datasheet-derived state machines and event scheduling in P2.

## P1 — Inverse WaveDrom

### Problem
Input: raster timing diagram. Output: canonical WaveDrom JSON representing ordered signal names, waveform symbols, bus values and scale. Source inversion is non-identifiable in general: different programs can render identically, and clipping can destroy information. The objective is visible canonical reconstruction, not recovery of hidden source syntax.

### Solution
1. Detect periodic gray grid lines, regular row rails, waveform origin and cell width.
2. Classify wave segments using deterministic geometry.
3. Extract text crops; subtract text-free renderer output for bus labels; use Tesseract on multiple antialiased/binary crop variants.
4. Rank OCR candidates by aligned local RGB residual against the official WaveDrom renderer (v3.11.0).
5. Expand unresolved labels with bounded character edits, including two-digit hex enumeration for short bus labels. Skip zero-residual fields.
6. Re-render the complete candidate and compare exact RGB pixels. Abstain from a verified result when layout or pixels do not agree.

This is analysis by synthesis: OCR proposes; the known renderer provides a strong verification objective. It avoids fine-tuning, GPU expenditure and external model dependencies.

### Evidence
Development results progressed from 0/3 to 1/3, 2/3, then 3/3 exact. The frozen P09 same-generator acceptance evaluation used 100 unique canonical programs from seeds 91001–91100, with no exact target overlap with seeds 90001–90100. All 100 were exact and pixel matched; initial OCR and geometry alone reconstructed 55/100. All 398 names, 398 wave rows and 408 bus values were exact. Zero false pixel matches. Median 3.377 s, p95 11.355 s, max 14.369 s. CPU only.
Run: https://github.com/protimroy/ta-nc_sideprojects/actions/runs/48474696327

### Challenges, failure modes and trade-offs
The original corpus had duplicate pairs and many clipped/overlapping labels. Geometry and OCR errors were confounded until they were separated. Antialiasing confused grid detection; quiet-scanline periodicity fixed that failure. OCR confused characters and missed correct hypotheses. Renderer scoring only helps if the correct string is explored, motivating bounded expansion. Worst-case latency increases with unresolved fields. Pixel matching establishes equivalence to the raster, not global source uniqueness. The held-out seeds share the same generator and small vocabulary: no claim of arbitrary external image, arbitrary WaveDrom syntax, font, scale, compression, or real-world generalization. Supported benchmark diagrams are flat regular rows with native hscale 1, x/./0/1/= symbols and two-digit uppercase hex buses.

## P2 — DDR2 simulator

### Problem
Simulate the Micron MT47H64M4BP-5E:B 256 Mbit DDR2 x4 device from physical pin inputs. The assignment references p9, but the target x4 60-ball FBGA is shown on printed p10, Figure 3. Four banks, 8192 rows per bank and 2048 four-bit columns per row yield 32 MiB logical capacity. DDR2 requires stateful behavior, not merely command-to-output classification.

### Solution
1. Translate physical ball names to logical digital pins. Decode active-low commands on rising differential CK.
2. Maintain per-bank open row, activation timestamp and precharge availability; enforce applicable timing constraints.
3. Use a sparse backing store keyed by bank, row and column, preserving unwritten X separately from high-impedance Z.
4. Schedule nominal half-cycle data and strobe events; implement BL4/8, sequential/interleaved order, CL3/4, masking and bus contention checks.
5. Model selected mode register settings, DLL wait, refresh, automatic precharge and a strict sampled cold-start/CKE sequence.
6. Accept JSONL pin inputs and emit JSONL device-driven DQ/DQS, time, phase and sleep state; reject unsupported operations explicitly.

The nominal 5 ns clock gives 2.5 ns data sample intervals. With CL3, WL2 and BL4, a WRITE at cycle 3 and READ at cycle 9 produces read data at 60, 62.5, 65 and 67.5 ns. The fixed physical trace writes A,5,F,0 and reads back those exact values.

### Evidence
43/43 unit tests, 64/64 seeded black-box traces across four banks, CL3/4, BL4/8, both burst types, boundary/random addresses, masked overwrites and refresh. 11,840 half-cycle samples and 768/768 read words verified against separately authored literal pin/burst tables and timestamp expectations. Actual CLI replay passed.
Run: https://github.com/protimroy/ta-nc_sideprojects/actions/runs/48477850324

### Challenges, failure modes and trade-offs
The correct package and address mapping matter (A10 is auto-precharge, A11 supplies column bit 10). DDR2 sequential BL8 ordering follows four-word prefetch groups. Timing constraints depend on the exact speed grade and initialization state. The simulator deliberately distinguishes unsupported transactions from supported behavior and preserves unknown data rather than inventing values. It uses nominal half-cycle samples rather than electrical setup/hold or analog strobe windows. AL=0, default extended mode, differential DQS, no ODT; no burst interruption or overlap; continuous sampled clock, conservative sleep/startup, no retention decay or comprehensive refresh-debt enforcement. Independent vendor HDL equivalence is outstanding: the exact-density historical model download was inaccessible. The acceptance oracle is separately implemented but shares the datasheet interpretation, so correlated specification mistakes remain possible. This is a scoped digital functional simulator, not a compliance oracle.

## Reproduction

Install Node 22, Python 3.12, Tesseract with English data and Liberation fonts. From the repository root:
    npm --prefix problem1 install --no-audit --no-fund
    python -m unittest discover -s problem2 -v
    python problem2/acceptance.py
    python demo/server.py

Open http://127.0.0.1:8765. The demo binds only to loopback; no external API calls. It limits upload size and subprocess runtime and is not a production public service.

References: WaveDrom tutorial https://wavedrom.com/tutorial.html; Micron 256Mb DDR2 SDRAM Rev J (November 2005) https://datasheet.octopart.com/MT47H64M4BP-5E:B-Micron-datasheet-43377.pdf. See problem1/results/P09_PROTOCOL.md and problem2/VALIDATION.md for protocols. Original assignment: projects.md.
