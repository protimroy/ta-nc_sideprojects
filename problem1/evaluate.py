"""Score image-only predictions on the frozen legacy WaveDrom smoke split.

Predictions JSONL: {"image": "<relative path>", "code": "<JSON string or object>"}.
No third-party packages required. Missing/invalid predictions count as failures.
This is a corpus-subset evaluator, not a general WaveDrom validator.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def parse_code(value):
    return json.loads(value) if isinstance(value, str) else value


def valid_subset(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("signal"), list):
        return False
    if not doc["signal"] or not isinstance(doc.get("config", {}), dict):
        return False
    for row in doc["signal"]:
        if not isinstance(row, dict):
            return False
        if not isinstance(row.get("name"), str):
            return False
        wave = row.get("wave")
        if not isinstance(wave, str) or not wave or set(wave) - set("x.01="):
            return False
        data = row.get("data", [])
        if not isinstance(data, list) or not all(isinstance(v, str) for v in data):
            return False
    return True


def normalize(doc):
    return (
        [(r["name"], r["wave"], r.get("data", [])) for r in doc["signal"]],
        doc.get("config", {}).get("hscale", 1),
    )


def score(expected, predictions):
    counts = dict(json_parseable=0, subset_valid=0, exact=0,
                  row_name_matches=0, row_wave_matches=0, row_data_matches=0,
                  row_slots=0, missing=0)
    details = []
    for image, truth in expected.items():
        if not valid_subset(truth):
            raise ValueError(f"Invalid reference: {image}")
        target, target_scale = normalize(truth)
        pred_rows, pred_scale = [], None
        valid = False
        if image not in predictions:
            counts["missing"] += 1
        else:
            try:
                doc = parse_code(predictions[image])
            except (TypeError, ValueError):
                pass
            else:
                counts["json_parseable"] += 1
                if valid_subset(doc):
                    counts["subset_valid"] += 1
                    pred_rows, pred_scale = normalize(doc)
                    valid = True
        exact = valid and target == pred_rows and target_scale == pred_scale
        counts["exact"] += int(exact)
        counts["row_slots"] += max(len(target), len(pred_rows))
        for a, b in zip(target, pred_rows):
            counts["row_name_matches"] += int(a[0] == b[0])
            counts["row_wave_matches"] += int(a[:2] == b[:2])
            counts["row_data_matches"] += int(a[0] == b[0] and a[2] == b[2])
        details.append({"image": image, "valid": valid, "exact": exact})
    n = len(expected)
    slots = counts["row_slots"]
    if not n or not slots:
        raise ValueError("Empty evaluation split")
    return {"examples": n, "counts": counts,
            "rates": {"json_parseable": counts["json_parseable"]/n,
                      "subset_valid": counts["subset_valid"]/n,
                      "exact": counts["exact"]/n,
                      "row_name": counts["row_name_matches"]/slots,
                      "row_name_and_wave": counts["row_wave_matches"]/slots,
                      "row_name_and_data": counts["row_data_matches"]/slots},
            "details": details}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("predictions", type=Path)
    ap.add_argument("--split", choices=["train", "validation", "test"], default="validation")
    args = ap.parse_args()
    manifest = json.loads((ROOT / "legacy_smoke_split.json").read_text())
    expected = {r["image"]: json.loads((ROOT / r["label"]).read_text())
                for r in manifest["splits"][args.split]}
    predictions = {}
    for line in args.predictions.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        image = row["image"]
        if image in predictions:
            raise ValueError(f"Duplicate prediction: {image}")
        if image not in expected:
            raise ValueError(f"Prediction outside selected split: {image}")
        predictions[image] = row["code"]
    print(json.dumps(score(expected, predictions), indent=2))


if __name__ == "__main__":
    main()
