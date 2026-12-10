# P01 — ChatGPT in-chat vision pilot (2026-12-09)

Three of five frozen legacy validation PNGs were retrieved from GitHub as actual image inputs. The assistant visually inferred signal names, transition indices and bus labels, then used deterministic string assembly. Each prediction was committed before the corresponding reference JSON was retrieved for comparison in this turn. This is an assisted in-chat pilot, not an API-only zero-shot benchmark; the assistant knew the corpus schema and had previously inspected other examples. No independent context reset, fixed token budget or timing measurement. The remaining two validation images (76 and 62) were not evaluated; the final test split was untouched in this pilot.

| Image | Exact | Name rows | Wave rows | Data rows | Wave characters |
|---|---:|---:|---:|---:|---:|
| 21 | 1 | 9/9 | 9/9 | 9/9 | 360/360 |
| 31 | 1 | 11/11 | 11/11 | 11/11 | 440/440 |
| 63 | 0 | 12/12 | 11/12 | 12/12 | 478/480 |
| Total | 2/3 | 32/32 | 31/32 | 32/32 | 1278/1280 |

Scored by direct structured comparison in JavaScript, using ordered signal names, wave strings, data arrays and hscale. The additional character-level metric counts exact positions. Predictions: P01_CHATGPT_PILOT.jsonl (commit c494989a46cf0c891ceabb2a585884167515d6d3), P01_CHATGPT_63.jsonl (commit f82320b387729d57d5f47e4f7a219860cd53f56b). Image 63 bench_aload has one transition placed one cell late, resulting in two mismatched symbols. No correction applied after label retrieval.

This establishes feasibility for regular synthetic diagrams at visible resolution, not generalization to arbitrary hardware diagrams. Next: evaluate the two remaining validation images, then compare a deterministic grid-based parser and an independent fixed-prompt VLM on fresh, family-disjoint examples. Do not fine-tune until baseline errors justify it. No external GPU job launched or paid API used for this pilot.
