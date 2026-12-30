"""Run on CPU with local-only providers and no database writes."""

import csv
import json
import re
import statistics
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import jiwer
import numpy as np
import pytesseract
from PIL import Image

from app import providers
from app.db import pack
from app.media import evidence
from app.settings import ROOT, cfg
from app.workflow import assess

sys.path.insert(0, str(ROOT / "scripts"))
from samples import card

folder = ROOT / "sample_data"
out = ROOT / "evaluation"
labels = json.loads((folder / "ground_truth/v1.json").read_text())
cfg.bucket = ""
cfg.speech = "whisper"
temp = tempfile.TemporaryDirectory()
providers.DATA = Path(temp.name)
rows = []
latency = []
for i, raw in enumerate(labels["cases"]):
    c = dict(zip(labels["fields"], raw, strict=True))
    n = evidence("note", "note", c["text"].encode())
    d = dict(
        id="run",
        order=dict(meter_id=c["order"], previous_reading=c["previous"]),
        state="",
        audit=[],
        conflicts=[],
        evidence=[n],
        pack=pack().model_dump(),
    )
    m = None
    raw_text = ""
    if c["image"]:
        if c["split"] == "holdout":
            card(c["image"], c["display_id"], c["display"])
        path = folder / "images" / (c["image"] + ".png")
        raw_text = pytesseract.image_to_string(Image.open(path))
        m = evidence("image", path.name, path.read_bytes())
        latency.append(m["latency"])
        d["evidence"].append(m)
    assess(d, "evaluation")
    baseline = bool(re.search(r"\d+", raw_text) and re.search(r"\d+", c["text"]))
    rows.append(
        dict(
            case=i + 1,
            split=c["split"],
            image=c["image"],
            baseline_ready=baseline,
            expected_ready=c["ready"],
            ready=d["valid"],
            expected_conflict=c["conflict"],
            conflict=bool(d["conflicts"]),
            missing_correct=bool(d["missing"]) == c["missing"],
            number_correct=n["fields"].get("current_reading") == c["note_value"],
            id_correct=n["fields"].get("meter_id") == c["order"],
            ocr_exact=(
                m["fields"].get("current_reading") == c["display"]
                and m["fields"].get("meter_id") == c["display_id"]
            )
            if m
            else None,
            baseline_ocr=(str(c["display"]) in raw_text and c["display_id"] in raw_text)
            if m
            else None,
            ms=m["latency"] if m else None,
        )
    )


def metrics(rs):
    avg = statistics.mean
    tp = sum(r["expected_conflict"] and r["conflict"] for r in rs)
    detected = sum(r["conflict"] for r in rs)
    expected = sum(r["expected_conflict"] for r in rs)
    return dict(
        n=len(rs),
        images=sum(r["ocr_exact"] is not None for r in rs),
        **{
            k: round(avg(r[k] for r in rs if r[k] is not None), 4)
            for k in [
                "missing_correct",
                "number_correct",
                "id_correct",
                "ocr_exact",
                "baseline_ocr",
                "ready",
            ]
        },
        outcome_accuracy=avg(r["ready"] == r["expected_ready"] for r in rs),
        baseline_outcome=avg(r["baseline_ready"] == r["expected_ready"] for r in rs),
        incorrect_completion=avg(r["ready"] and not r["expected_ready"] for r in rs),
        precision=tp / detected if detected else None,
        recall=tp / expected if expected else None,
        f1=2 * tp / (detected + expected) if detected + expected else None,
    )


audio = []
for name, ref in labels["audio"].items():
    m = evidence("audio", name, (folder / "audio" / name).read_bytes(), "en")

    def clean(t):
        return re.sub("[.,]", "", t.lower())

    a, b = clean(ref), clean(m["text"])
    audio.append(
        dict(
            name=name,
            transcript=m["text"],
            wer=jiwer.wer(a, b) if b else None,
            cer=jiwer.cer(a, b) if b else None,
            ms=m["latency"],
            cold=m.get("cold"),
            error=m["error"],
            extracted=m["fields"],
            id_correct=m["fields"].get("meter_id") == "WM1024",
            reading_correct=m["fields"].get("current_reading") == 4580,
        )
    )
latency.extend(a["ms"] for a in audio)
result = dict(
    dataset=labels["version"],
    dev=metrics(rows[:6]),
    holdout=metrics(rows[6:]),
    media_median_ms=float(np.median(latency)),
    media_p95_ms=round(float(np.percentile(latency, 95)), 2),
    api_usd_per_ready_case=0,
    hosting_cost=None,
    human_escalation_rate=None,
    versions={
        "Tesseract": str(pytesseract.get_tesseract_version()).splitlines()[0],
        "Whisper": Path(cfg.whisper_model).name,
        "faster-whisper": version("faster-whisper"),
        "OpenCV": version("opencv-python-headless"),
    },
    audio=audio,
    cases=rows,
)
(out / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
with open(out / "results.csv", "w") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
report = [
    "# Drishti AI benchmark",
    "Synthetic display cards and notes. Two synthetic English recordings share one script. Local CPU. Ratios range from zero to one.",
    "",
    "| Measure | Development | Holdout |",
    "|---|---:|---:|",
]
for k, v in result["dev"].items():
    report.append(f"| {k} | {v} | {result['holdout'][k]} |")
report += ["", "## Speech", ""]
for a in audio:
    report.append(
        f"- {a['name']} · {a['ms']} ms · WER {a['wer']} · CER {a['cer']} · {a['transcript'] or a['error']} · {a['extracted']}"
    )
report += [
    "",
    f"Median {result['media_median_ms']} ms and P95 {result['media_p95_ms']} ms across {len(latency)} media calls. One cold speech load. Local API fees $0. Hosting cost and human escalation rates unavailable.",
    "",
    str(result["versions"]),
    "",
    "## Failure review",
    "",
]
for r in rows:
    if r["ready"] != r["expected_ready"] or r["ocr_exact"] is False:
        report.append(
            f"- Case {r['case']} · {r['image']} · ready {r['ready']} · exact OCR {r['ocr_exact']}"
        )
report += [
    "",
    "A missed spoken reading requires human correction. Holdout IDs differ but share a synthetic template. No field accuracy claim. See EVALUATION.md for protocol.",
]
(out / "benchmark_report.md").write_text("\n".join(report) + "\n")
