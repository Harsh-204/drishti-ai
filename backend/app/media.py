import hashlib
import time
from io import BytesIO

import cv2
import numpy as np
import pymupdf
import pytesseract
from PIL import Image, ImageOps

from . import providers as io
from .extract import extract, extract_note, flagged, normalize
from .settings import cfg
from .workflow import now, uid


def image_data(data):
    im = Image.open(BytesIO(data), formats=["PNG", "JPEG"])
    if im.width * im.height > 16000000:
        raise ValueError()
    mime = Image.MIME[im.format]
    im = ImageOps.exif_transpose(im)
    im.thumbnail((2200, 2200))
    return np.asarray(im.convert("L")), mime


def ocr(gray, meta, page=1):
    region = gray
    if meta["kind"] == "document":
        # Exclude white margins from quality checks without changing OCR coordinates.
        x, y, w, h = cv2.boundingRect(
            cv2.threshold(gray, 195, 255, cv2.THRESH_BINARY_INV)[1]
        )
        if w and h:
            region = gray[y : y + h, x : x + w]
    contrast = region.std()
    light = region.mean()
    focus = cv2.Laplacian(region, cv2.CV_64F).var()
    reasons = []
    if gray.shape[1] < cfg.min_width or gray.shape[0] < 100:
        reasons.append("low resolution")
    if light < cfg.min_light:
        reasons.append("underexposed")
    if light > cfg.max_light and (
        meta["kind"] != "document" or contrast < cfg.min_contrast
    ):
        reasons.append("overexposed")
    if contrast < cfg.min_contrast:
        reasons.append("low contrast")
    if focus < cfg.min_focus:
        reasons.append("blurred")
    meta.update(
        quality=dict(
            focus=round(float(focus), 1),
            brightness=round(float(light), 1),
            contrast=round(float(contrast), 1),
            width=gray.shape[1],
            height=gray.shape[0],
            warnings=reasons,
        ),
        provider="Tesseract",
        model=str(pytesseract.get_tesseract_version()).splitlines()[0],
    )
    if reasons:
        meta["error"] = "Photo is " + ", ".join(reasons) + ". Retake or replace it."
        return ""
    enhanced = cv2.createCLAHE(clipLimit=2).apply(gray)
    if meta["kind"] == "image":
        meta["processed"] = io.save(cv2.imencode(".png", enhanced)[1].tobytes())
    rows = pytesseract.image_to_data(
        enhanced, config="--psm 6", output_type=pytesseract.Output.DICT, timeout=12
    )
    lines = {}
    for i, word in enumerate(rows["text"]):
        if not word.strip():
            continue
        line = tuple(rows[k][i] for k in ["block_num", "par_num", "line_num"])
        lines.setdefault(line, []).append(word)
        meta["boxes"].append(
            dict(
                text=word,
                page=page,
                score=float(rows["conf"][i]),
                rect=[
                    rows[k][i] / gray.shape[j % 2]
                    for j, k in enumerate(["top", "left", "height", "width"])
                ],
            )
        )
    return "\n".join(" ".join(words) for words in lines.values())


def document(data, meta):
    results = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass or not 1 <= len(pdf) <= 8:
            raise ValueError()
        for i, page in enumerate(pdf):
            text = page.get_text()[:8000]
            if not text.strip():
                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    colorspace=pymupdf.csGRAY,
                    clip=pymupdf.Rect(0, 0, 1200, 1600),
                )
                text = ocr(
                    np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width),
                    meta,
                    i + 1,
                )
            results.append(dict(page=i + 1, text=text, fields=extract(text)))
    meta.update(pages=results)
    return "\n".join(r["text"] for r in results)


def evidence(kind, name, data, language="auto", cloud=False):
    start = time.perf_counter()
    m = dict(
        id=uid(),
        time=now(),
        name=name,
        kind=kind,
        confirmed=kind != "audio",
        boxes=[],
        cost=0,
        provider="Drishti AI",
        model="rules-1",
        confidence="Unknown",
        error="",
        digest=hashlib.sha256(data).hexdigest(),
    )
    text = ""
    if kind == "note":
        text = data.decode()
        m.update(mime="text/plain", confidence="Worker entry")
    else:
        if kind == "audio":
            m["mime"] = next(
                (
                    mime
                    for sig, mime in [
                        (b"RIFF", "audio/wav"),
                        (b"OggS", "audio/ogg"),
                        (b"\x1aE\xdf\xa3", "audio/webm"),
                        (b"ID3", "audio/mpeg"),
                        (b"fLaC", "audio/flac"),
                        (b"\xff", "audio/mpeg"),
                    ]
                    if data.startswith(sig)
                ),
                "audio/mp4" if data[4:8] == b"ftyp" else "",
            )
            if not m["mime"]:
                raise ValueError()
            m["seconds"] = io.duration(data)
            try:
                text = io.speech(data, language, m)
            except Exception:
                m["error"] = (
                    "Transcription unavailable. Retry, replace or type a transcript."
                )
        elif kind == "document" and data.startswith(b"%PDF"):
            m.update(
                mime="application/pdf", provider="PyMuPDF", model=pymupdf.VersionBind
            )
            text = document(data, m)
        else:
            gray, m["mime"] = image_data(data)
            try:
                text = ocr(gray, m)
            except (RuntimeError, OSError):
                m["error"] = "OCR unavailable. Retry or request review."
        m["file"] = io.save(data)
    if kind == "note":
        fields, m["error"] = extract_note(text)
    else:
        fields = extract(text)
    if (
        kind == "image"
        and not fields
        and not m["error"]
        and cloud
        and cfg.gemini_api_key
    ):
        try:
            fields = io.vision(data, m)
        except Exception:
            m["error"] = "Cloud extraction failed. Retry or replace the photo."
    if m["boxes"]:
        scores = [b["score"] for b in m["boxes"] if any(v.isdigit() for v in b["text"])]
        if scores:
            m["confidence"] = (
                f"Lowest numeric OCR score {min(scores):g} / 100 (uncalibrated)"
            )
    if flagged(text):
        m["error"] = (
            "Check the photograph. Replace the incorrect source and revise this note."
        )
    if (
        kind == "image"
        and not {"meter_id", "current_reading"}.intersection(fields)
        and not m["error"]
    ):
        m["error"] = (
            "Cannot read the meter. Crop the display or upload a clearer image."
        )
    if kind == "document" and not {
        "meter_id",
        "previous_reading",
        "work_order_id",
    }.issubset(fields):
        m["error"] = m["error"] or "Check document ID, meter ID and previous reading."
    if kind == "document":
        if any(
            len({r["fields"][k] for r in m.get("pages", []) if k in r["fields"]}) > 1
            for k in fields
        ):
            m["error"] = "Pages disagree. Replace the document or escalate."
    if kind == "image" and any(
        b["score"] < 65 and any(c.isdigit() for c in b["text"]) for b in m["boxes"]
    ):
        m["error"] = m["error"] or "Low OCR confidence. Check or retake the image."
    m.update(
        text=text,
        fields=fields,
        normalized=normalize(text),
        latency=round((time.perf_counter() - start) * 1000, 1),
    )
    return m
