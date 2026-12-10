# P02 — Deterministic pixel geometry (2026-12-09)

Executed the JavaScript pixel decoder on actual repository PNG bytes using the connected GitHub service and JavaScript runtime. No external model endpoint, GPU, or paid job. PNG decoder supports 8-bit non-interlaced PNG; geometry expects RGB/RGBA and the legacy renderer's 40 cells, 40 px cell width, 30 px row height and 20 px right margin. Geometry infers left origin from width. It samples top/bottom signal rails and bus boundary strokes away from text, and rejects uncertain rails. This is a renderer-specific parser, not arbitrary timing diagram recognition.

## Development hybrid comparison

Frozen P01 VLM predictions supply ordered row names, bus row types and bus labels. P02 reconstructs wave strings from pixels. Three images already scored in P01 were used to develop the parser, so this is an in-sample comparison. The bus boundary detector was revised after detecting text interference in image 31. P02 output was committed before re-scoring.

| Image | P01 exact waveform rows | P02 exact waveform rows | P02 exact diagram |
|---|---:|---:|---:|
| 21 | 9/9 | 9/9 | yes |
| 31 | 11/11 | 11/11 | yes |
| 63 | 11/12 | 12/12 | yes |
| total | 31/32 | 32/32 | 3/3 |

P02 exact waveform characters 1280/1280 versus P01 1278/1280. The one correction is bench_aload in image 63.

## Additional pixel-only validation

Using the same rail/boundary thresholds, removed all VLM input, inferred row count from image height and recognized bus boundaries by their paired top/bottom diagonal strokes. Predictions committed before retrieving individual reference files for comparison in this turn. Prior corpus audit had inspected the full JSONL, so not a clean blind holdout.

| Image | Rows exact | Wave characters exact |
|---|---:|---:|
| 76 | 30/30 | 1200/1200 |
| 62 | 27/27 | 1080/1080 |
| total | 57/57 | 2280/2280 |

No signal names or data labels reconstructed in pixel-only mode; placeholder names and empty arrays are not complete WaveDrom predictions. Do not report these two images as exact diagram reconstruction. Final test split not evaluated here.

## Reproduce

Node.js CLI (wrapper committed but not separately executed; underlying modules executed in JS):

    cd problem1
    node run_pixel_geometry.mjs wavedrom_dataset/timing_diagrams/76.png

Optional second argument is a VLM WaveDrom JSON file (not JSONL). Outputs JSONL compatible with evaluation format in hybrid mode.

Artifacts: P02_HYBRID_PILOT.jsonl; P02_PIXEL_ONLY_VALIDATION.jsonl. Next: fresh family-disjoint renderings with variable geometry, separate deterministic layout estimation, and OCR for labels/names; compare against independently prompted VLM. Do not fine-tune unless residual failure warrants it. Current PNG decoder is a pilot implementation for trusted repo images, not hardened for untrusted uploads.
