"""Run an image-only baseline against an OpenAI-compatible chat completions URL.

Set VLM_CHAT_URL to the full /chat/completions URL and optionally VLM_API_KEY.
Use --model for the provider's model identifier. No ground truth is sent.
"""
import argparse
import base64
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROMPT = ("Transcribe this timing diagram as a WaveDrom JSON object. "
          "Preserve row order, exact signal names, wave symbols and bus data labels. "
          "Use the keys signal and config; each signal row has name, wave and data. "
          "Return only JSON, no markdown or explanation. Do not invent unreadable labels.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--split", choices=["validation", "test"], default="validation")
    p.add_argument("--max-tokens", type=int, default=8192)
    p.add_argument("--timeout", type=int, default=180)
    a = p.parse_args()
    endpoint = os.environ["VLM_CHAT_URL"]
    headers = {"Content-Type": "application/json"}
    if os.getenv("VLM_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["VLM_API_KEY"]
    rows = json.loads((ROOT / "legacy_smoke_split.json").read_text())["splits"][a.split]
    with a.output.open("x", encoding="utf-8") as f:
        for row in rows:
            image = row["image"]
            data = base64.b64encode((ROOT / image).read_bytes()).decode("ascii")
            body = {"model": a.model, "temperature": 0, "max_tokens": a.max_tokens,
                    "messages": [{"role": "user", "content": [
                        {"type": "text", "text": PROMPT},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + data}}]}]}
            req = Request(endpoint, json.dumps(body).encode(), headers, method="POST")
            with urlopen(req, timeout=a.timeout) as response:
                result = json.load(response)
            choice = result["choices"][0]
            prediction = {"image": image, "code": choice["message"]["content"],
                          "finish_reason": choice.get("finish_reason"), "model": a.model}
            f.write(json.dumps(prediction) + "\n")
            f.flush()
            print(image, choice.get("finish_reason"), flush=True)


if __name__ == "__main__":
    main()
