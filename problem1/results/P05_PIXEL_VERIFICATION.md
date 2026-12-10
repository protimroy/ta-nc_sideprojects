# P05 — Pixel verification and rendering preflight

## Verification

Implemented aligned RGB/RGBA comparison on actual decoded repository PNG pixels.
For each image pair report absolute pixel error, changed pixel count, foreground
IoU and foreground change fraction, plus per-row label and per-time-cell differences.
Dimension mismatch is explicitly non-comparable. Exact equality is separate from
thresholded comparison. The same-renderer, same-layout condition is essential;
this is not a general cross-renderer equivalence metric.

Executed on image 63 with an exact copy and controlled local pixel-patch
perturbations (not actual re-rendered WaveDrom candidates):

| Control | Changed pixels | Correct localization |
|---|---:|---|
| Identity | 0 | No discrepancy |
| Bus label | 88 | Row 11, cell 1 |
| Wave rail | 34 | Row 2, cell 1 |
| Signal name | 95 | Row 1 name region |

A local wave modification changed only 0.00519% of all pixels, demonstrating
why global similarity alone is inadequate. Region-level metrics are useful
for localization but cannot establish source identity where rendering loses
information.

## Rendering preflight

Audited all 32 exact-JSON-deduplicated legacy examples with a conservative
text-width heuristic: 40 px base cell width, 9 px character width, 20 px
bus-label padding and 20 px name-region padding. The planner estimates required
horizontal scale from each bus segment's duration and label length.

- 7 examples require no increase under this estimate.
- 25 require increased horizontal scale.
- 1,925 bus-label instances are estimated overflow risks.
- Maximum estimated name region width: 434 px.
- One example requests scale 24; this may be unsupported or impractical.
  The previous dynamic geometry decoder also has a bounded pitch search.
  Do not assume the larger scales are supported or the decoder handles them.

This is a source-side preflight, not measured renderer text extents or a
successful rerender. A real SVG bounds/overlap check, verified renderer
capabilities, and fresh independent test corpus are required before accepting
new examples.

## Reproduce (CLI wrappers committed but not independently run)

    cd problem1
    node run_pixel_verify.mjs reference.png candidate.png
    node run_render_plan.mjs original.json planned.json

Artifacts: P05_PIXEL_CONTROLS.json, P05_RENDER_PREFLIGHT.json.
No external inference or GPU spend. Actual WaveDrom rendering remains blocked
in the current runtime: package not installed and GitHub DNS resolution failed.
Next: use an environment with the actual renderer, validate text extents and
layout, and run real render->invert->render checks. Do not tune on the final test
split.
