# Timing Lab — proposed solutions

Original problem statements by Thomas Dybdahl Ahle (Normal Computing), in [projects.md](projects.md) and [thomasnormal/projects](https://github.com/thomasnormal/projects). This contribution by Protim Roy implements both challenges. It preserves the original assignment and excludes the legacy generated corpus and experimental training scripts.

- P1: deterministic inverse WaveDrom; 100/100 exact and pixel-perfect on fresh same-generator cases, no false matches.
- P2: datasheet-driven DDR2 digital simulator; 43 unit tests, 64/64 traces and 768/768 read words. No external vendor-model equivalence claim.

See [SOLUTIONS.md](SOLUTIONS.md) for full methods, evidence, limitations and reproduction. Interactive portfolio: https://www.protimroy.com/timing-lab/ (P1 recorded replay, P2 live browser Python). Native execution: install Node 22, Python 3.12, Tesseract eng and Liberation fonts; `npm --prefix problem1 install`; `python demo/server.py`. Reproduce P1: `npm --prefix problem1 run benchmark -- 100 91001`; P2: `python -m unittest discover -s problem2 -v` and `python problem2/acceptance.py`.
