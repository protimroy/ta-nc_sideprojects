# P03 — Dynamic geometry (2026-12-09)

Implemented automatic grid origin, pitch, cycle count, row height and row count inference from grayscale grid strokes and paired rails in the first cell. Geometry normalization samples rail positions and bus boundary strokes relative to inferred dimensions. No VLM or reference labels passed to this decoder.

## Executed results

| Experiment | Cases | Exact waveform rows | Notes |
|---|---:|---:|---|
| Original legacy validation | 5/5 | 89/89 (3560 characters) | Existing development images; no final test evaluated |
| Fresh seeded stylized raster fixtures | 30/30 | 241/241 | Variable durations, margins, row counts, integer horizontal and vertical scales, binary and bus waveforms |
| Rescaled legacy PNGs | 15/15 | 267/267 | Nearest-neighbor 2x horizontal, vertical and both axes; invariance against original decoded waves |
| Missing-grid negative controls | 5/5 rejected | n/a | Removed gray grid strokes from synthetic fixtures |

All 30 synthetic fixtures recovered exact layout parameters. These fixtures are produced by a custom raster drawing routine, not the WaveDrom renderer. They are not evidence of generalization to different renderer families. Repeated rescalings are not independent examples. The geometry decoder requires a regular visible grid, uncropped initial unknown-state rails for each row, aligned flat rows, supported RGB/RGBA PNG, and the relative WaveDrom rail/bus geometry. No robustness claim for lossy compression, rotation, arbitrary scaling, missing rows, irregular grids or arbitrary wave symbols.

The underlying JavaScript functions were executed in the connected runtime on repository PNG bytes and generated pixel arrays. The Node CLI wrapper was committed but not independently executed. No GPU charges. OCR comparison and end-to-end new diagram reconstruction remain pending: local Tesseract is installed but actual repository images could not be downloaded into that local runtime (DNS unavailable); connector exposes images to the separate JS runtime. No actual new WaveDrom rendering performed.

## Reproduce

    cd problem1
    node run_dynamic_geometry.mjs --selftest
    node run_dynamic_geometry.mjs wavedrom_dataset/timing_diagrams/76.png

The output contains inferred layout and waveform rows with placeholder names and empty data arrays. It is not a complete WaveDrom document. Next bounded gate: text recognition (signal names and bus labels) from detected crops, new actual WaveDrom-rendered examples, and independent final benchmark. No fine-tuning unless measurable residual failures warrant it.
