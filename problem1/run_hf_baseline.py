"""P01: five frozen validation images, Qwen2.5-VL-7B, greedy decoding."""
import json
import time
from pathlib import Path
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
from evaluate import score
from run_baseline import PROMPT

ROOT = Path(__file__).resolve().parent
MODEL = "Qwen/Qwen2.5-VL-7B-Instruct"
rows = json.loads((ROOT / "legacy_smoke_split.json").read_text())["splits"]["validation"]
processor = AutoProcessor.from_pretrained(MODEL, max_pixels=1280*28*28)
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    MODEL, torch_dtype=torch.bfloat16, device_map="auto", attn_implementation="sdpa"
).eval()
print("GPU", torch.cuda.get_device_name(), "MODEL", MODEL, flush=True)
predictions = {}
for row in rows:
    path = row["image"]
    with Image.open(ROOT / path) as im:
        img = im.convert("RGB")
    messages = [{"role":"user","content":[{"type":"image","image":img},
                                           {"type":"text","text":PROMPT}]}]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=[text], images=[img], return_tensors="pt").to(model.device)
    start = time.monotonic()
    with torch.inference_mode():
        generated = model.generate(**inputs, max_new_tokens=8192, do_sample=False)
    suffix = generated[:, inputs.input_ids.shape[1]:]
    output = processor.batch_decode(suffix, skip_special_tokens=True)[0]
    predictions[path] = output
    print("PREDICTION", json.dumps({"image":path,"code":output,"tokens":suffix.shape[1],
          "seconds":round(time.monotonic()-start,2),"original_size":img.size}), flush=True)
    expected = {r["image"]:json.loads((ROOT/r["label"]).read_text())
                for r in rows if r["image"] in predictions}
    print("PARTIAL_METRICS", json.dumps(score(expected,predictions)),flush=True)
print("FINAL_METRICS",json.dumps(score(expected,predictions)),flush=True)
