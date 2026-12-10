# P06 — Controlled inverse-rendering candidate ranking

Executed official WaveDrom 3.11.0 browser bundle (GitHub wavedrom/wavedrom.github.io wavedrom.min.js blob 99a8e7c4d4ed91884d4c75bb31a627b96ecfe6cc, default skin blob 5e6947358137ef820f3ba55b9ab0df53c38de5c5). Exposed its internal renderAny function in the isolated JavaScript runtime. Rendered 12 candidate ONML/SVG trees, all distinct.

Local raster test used CairoSVG with a manually transferred compact representation of the official renderer output: relevant SVG definitions, styling, transforms and candidate-dependent text and wave-brick changes. This is not a direct package-to-raster integration test. Reference and candidates use identical rasterization settings; all candidates include the true program by construction. Unique zero-residual candidate recovered among 12 combinations. See P06_CONTROLLED_SEARCH.json for measured local pixel residuals.

Signal name sig0 vs sigO, bus B8 vs 88 vs 38, wave x01. vs x0.1, hscale 2. No VLM, paid compute or neural training.

The new inverse_search.mjs is a separate reproducible integration entry point using official npm WaveDrom and sharp. It has not been executed end-to-end: local runtime cannot resolve GitHub or npm hostnames and WaveDrom is not installed there. Its --selftest is a controlled test, not a benchmark. Different raster backends/fonts may yield nonzero residuals even for correct programs. The current ranker compares aligned equal-size images and flags ambiguity and dimension mismatch; it is a bounded enumerator, not an automatic candidate generator or region-guided optimizer. Do not infer recovery of clipped text or source uniqueness beyond the candidate set.

Run:
    cd problem1
    npm install --no-save wavedrom@3.11.0 sharp
    node inverse_search.mjs --selftest
    node inverse_search.mjs reference.png candidates.jsonl

Next gate: execute the integrated harness with real renderer/raster dependencies, produce fresh visible-label reference images, measure candidate-set recall and exact/ambiguous outcomes, then implement residual-guided local candidate generation and compare with OCR-only/VLM-only.
