# P04 — Renderer-specific template OCR pilot

Executed on five actual repository PNGs using decoded pixels in the connected JavaScript runtime. Three prior in-chat predictions (21, 31, 63) were used as calibration text; two remaining legacy validation images (76, 62) were used for evaluation. This is a pilot, not a clean blind or family-disjoint benchmark. No final test evaluated.

The recognizer uses blue glyph slots with fixed monospace pitch and right alignment for names, and grayscale connected column runs inside detected bus segments for data. Glyph masks are normalized to 12x12 and matched to calibrated examples. Unsupported/ambiguous glyphs return '?'; clipped leftmost name slots are flagged. Calibration produced 739 name glyph examples and 181 bus token examples (4 skipped). Only the observed name alphabet is available; all hexadecimal bus characters were represented.

| Subset | Wave rows | Full names | Visible name chars | Bus values | Complete rows |
|---|---:|---:|---:|---:|---:|
| Calibration | 32/32 | 25/32 | 739/739 | 169/185 | 25/32 |
| Validation | 57/57 | 8/57 | 1269/1534 | 172/337 | 8/57 |

Visible name metric compares suffix positions, excluding the first partially clipped slot when flagged; it does not measure full names or count omitted prefix characters. 18 of 57 validation labels were flagged as clipped. Full name comparison is strict. Bus values with unknown glyphs/missing tokens: 132/337. Validation exact bus values by length and duration:

| Reference length | Segment width | Exact |
|---|---|---:|
| 1–2 | 1 cell | 111/111 |
| 1–2 | multiple cells | 51/54 |
| 3–4 | 1 cell | 0/17 |
| 5+ | 1 cell | 0/141 |
| 5+ | multiple cells | 10/14 |

The reference length is used only for post-hoc stratification. A visual check of image 76 reveals overlapping multi-digit bus labels and names clipped at the left raster boundary. The current parser also deliberately crops inside cell boundaries, which compounds overflow failures; these failures are not all proven information-theoretically irrecoverable. Calibration character coverage lacks uppercase and some lowercase/digits for signal names. Full OCR remains a failed gate.

## Decision

Do not fine-tune on the current dataset. First repair the render/data contract: wide enough left margin and horizontal scaling for longest bus label, verify visibility/overlap, generate independent cases and use comprehensive OCR (or font-complete calibrated templates) for the remaining text task. For arbitrary existing images, explicitly flag clipped and overlapping text as uncertain and avoid claiming exact inversion. A VLM may help recover context, but cannot guarantee missing content.

Predictions frozen in P04_TEMPLATE_OCR.jsonl before comparison in this turn. Underlying JS functions executed; Node wrapper committed but not separately executed. No new WaveDrom renders or Tesseract benchmark performed. No GPU/API charges.

Reproduce:
    cd problem1
    node run_text_ocr.mjs wavedrom_dataset/timing_diagrams/76.png wavedrom_dataset/timing_diagrams/62.png
