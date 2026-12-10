# Inverse WaveDrom: completion plan

Scope: Project 1 only. Project 2 (DRAM simulator) remains separate. No architecture research or training sweep is required to finish the engineering MVP.

## Verified repository audit (2026-12-09)

Original main: b63a1ebe95e76652f96ed8c1702e6c5598372f6e.
- 100 Verilog files, 33 unique exact source blobs.
- 75 manifest rows, 75 valid JSONL records; every referenced manifest path exists.
- 32 unique Verilog sources among successful samples; 32 unique image blobs, 32 unique WaveDrom blobs and 32 unique parsed JSON targets.
- Each successful source blob maps to exactly one unique image and target; no target is shared across distinct source blobs. 43 duplicate pairs.
- Existing outputs use flat signal rows, string-array data and x . 0 1 = wave symbols with hscale 1.
- Generator enumerates unsorted source filenames; the manifest is the authoritative source mapping, not numeric file names. Generator also needs deterministic seeds, provenance, failure reporting and dependency pinning before scaling. Upstream source licensing must be checked before redistribution.

The frozen legacy split uses 22/5/5 distinct source/image/label groups. It is a smoke/development fixture, not an independent generalization benchmark. Do not train on the test set or tune on test results.

## Phase 1: image-only baseline

From problem1, configure VLM_CHAT_URL (full OpenAI-compatible chat/completions URL) and VLM_API_KEY if required. Pick a model which actually supports images at the necessary resolution. Images are sent to the configured provider; use a trusted endpoint. The runner makes one call per image, without reference labels, and records raw outputs and finish reasons. Existing output paths are not overwritten.

    python run_baseline.py --model MODEL_ID --split validation --output validation.jsonl
    python evaluate.py validation.jsonl --split validation

Use validation to identify failures. The evaluator reports JSON parseability, corpus-subset validity, canonical exact match (ordered names/waves/data and hscale), and row-position metrics. It does not validate full WaveDrom syntax, render equivalence, or arbitrary diagrams. This code has not yet been executed in a Python runtime or against a model endpoint.

## Phase 2: fresh dataset and benchmark

Generate a controlled corpus with independent template/source families, simulation seeds, signal counts, time spans, bus widths and font/render scales. Begin with ~1,000 distinct pairs as a development target, not a claim of sufficiency. Record hashes, provenance, dependency versions, seeds, failures and image dimensions. Split by source/template family, and enforce exact and near-duplicate image/label checks across partitions. Create a separate held-out evaluation set, including manually authored and real-world examples where reuse is permitted. Check label visibility and renderer round trips. Original code is not always uniquely identifiable from raster pixels: target a canonical visible representation, flag ambiguous/cropped cases, and report render/semantic equivalence separately.

## Phase 3: model and verifier

Compare image-only prompting and a non-LLM baseline where feasible. Run one parameter-efficient supervised fine-tune of an accessible vision-language model only if baseline errors and dataset quality justify it. Keep the same held-out benchmark, report absolute metrics, token/latency costs, error categories and limitations; no tuning on the final test. Add safe JSON/schema validation and a sandboxed WaveDrom renderer, with optional bounded repair. Report raw and repaired metrics separately. A negative fine-tuning result is acceptable.

## Phase 4: release

Deliver image upload -> JSON -> re-render preview, reproducible setup and baseline/ablation table. Define the supported diagram subset, report failure examples and document limits. Release only after reproducible end-to-end smoke tests, a non-leaky fresh benchmark and an honest results report. Do not claim solved general WaveDrom inversion from the 32 legacy samples.
