# P01 harness execution — 2026-12-09

Executed the exact committed evaluate.py and run_baseline.py in a local Python runtime after reconstructing their contents and verifying Git blob IDs:
- evaluate.py: b54fd82a289e3783331219ab8edcb21012421af1
- run_baseline.py: 1257ba20b733391dca74feae7d579433aad3d0f7

Python compilation passed for both. Nine controlled unit/integration tests passed:
1. Oracle prediction yields all scores 1.
2. Missing prediction yields all scores 0.
3. Malformed JSON is rejected.
4. Out-of-subset wave syntax is rejected.
5. Wrong waveform with correct names incurs a waveform penalty.
6. Extra row incurs a row metric penalty.
7. Invalid reference raises an exception.
8. Wrong horizontal scale fails canonical exact match.
9. Local mock HTTP endpoint receives base64 image and prompt (not label); writes prediction JSONL; evaluator returns exact match 1 for the known fixture.

Mock HTTP response was scripted, not model-generated. No real VLM results are available. Runtime had torch 2.10.0+cpu, no CUDA, no transformers, no Hugging Face model cache, no configured VLM endpoint; Git clone failed DNS resolution. No paid compute launched.

Next: on a machine running Ollama with the vision-capable qwen3.5:9b model:
```bash
git fetch origin
git switch finish/inverse-wavedrom
git pull --ff-only
cd problem1
export VLM_CHAT_URL=http://127.0.0.1:11434/v1/chat/completions
uv run --no-project python run_baseline.py --model qwen3.5:9b --split validation --timeout 600 --output validation-qwen35.jsonl
uv run --no-project python evaluate.py validation-qwen35.jsonl --split validation
```
Do not evaluate the final test set yet. P01 real-model benchmark remains blocked until an endpoint is available.
