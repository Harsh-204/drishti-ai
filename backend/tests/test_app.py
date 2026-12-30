import os
import tempfile
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

run = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + str(Path(run.name) / "tests.db"),
    ENVIRONMENT="development",
    SPEECH="off",
    BUCKET="",
    GEMINI_API_KEY="",
    PACK_FILE="water.json",
)

from app import providers
from app.db import Base, Session, User, engine, pack
from app.extract import extract, normalize
from app.main import app
from app.settings import ROOT, cfg
from app.workflow import Pack

p = "/api/v1"
case = p + "/inspections/WO-1024"
review = p + "/reviews/WO-1024"
note = "Meter number WM ek zero do chaar hai aur reading four five eight zero hai."


@pytest.fixture()
def c(monkeypatch, tmp_path):
    monkeypatch.setattr(providers, "DATA", tmp_path)
    Base.metadata.drop_all(engine)
    with TestClient(app, headers={"X-Drishti": "1"}) as x:
        assert x.get(p + "/tasks").status_code == 401
        login(x)
        assert x.post(p + "/tasks/WO-1024/start").status_code == 200
        yield x


def login(c, role="worker"):
    assert c.post(p + "/login", json={"id": role}).status_code == 200


def post(c, text=note, replaces=""):
    r = c.post(case + "/observations", json={"text": text, "replaces": replaces})
    assert r.status_code == 200
    return r.json()


def file(c, name, kind="image", replaces=""):
    folder = {"image": "images", "document": "documents", "audio": "audio"}[kind]
    return c.post(
        case + "/upload/" + kind,
        params={"replaces": replaces},
        files={"file": (name, (ROOT / "sample_data" / folder / name).read_bytes())},
    )


@pytest.mark.parametrize(
    "value,expected",
    [
        ("ek zero do chaar", "1024"),
        ("four five eight zero", "4580"),
        ("chaar hazaar chaar sau pachaas", "4450"),
        ("चार पाँच आठ शून्य", "4580"),
        ("४५८०", "4580"),
    ],
)
def test_normalize(value, expected):
    assert normalize(value) == expected


def test_mixed():
    assert extract(note) == dict(meter_id="WM1024", current_reading=4580)
    assert extract("Pichli reading chaar hazaar chaar sau pachaas thi.") == {
        "previous_reading": 4450
    }
    assert extract("Reading 4580 nahi, 4850 hai.") == {"current_reading": 4850}
    for text in ["reading -23", "reading 45.6", "reading for 580"]:
        assert not extract(text)


def test_config():
    raw = pack().model_dump()
    raw["rules"][0]["operator"] = "exec"
    with pytest.raises(ValueError):
        Pack.model_validate(raw)


def test_change(c, monkeypatch, tmp_path):
    raw = pack().model_dump()
    raw["version"] = "2"
    raw["rules"][0]["operator"] = "gt"
    path = tmp_path / "new.json"
    path.write_text(Pack.model_validate(raw).model_dump_json())
    monkeypatch.setattr(cfg, "pack_file", str(path))
    assert c.get(case).json()["pack"]["version"] == "1.0"
    d = c.post(p + "/tasks/WO-1025/start").json()
    assert d["pack"]["version"] == "2"
    d = c.post(
        p + "/inspections/WO-1025/observations", json={"text": "Reading 4450"}
    ).json()
    assert not d["checks"][-1]["result"]


def test_report_review(c):
    d = post(c)
    assert d["missing"] and not d["valid"]
    assert c.post(case + "/submit").status_code == 409
    d = file(c, "clear.png").json()
    assert d["valid"] and d["calculations"] == {"Consumption": "130 m³"}
    m = d["evidence"][-1]
    assert (
        m["boxes"] and m["quality"]["focus"] > 0 and "uncalibrated" in m["confidence"]
    )
    assert c.get(case + "/files/" + m["id"]).content.startswith(b"\x89PNG")
    assert file(c, "clear.png").status_code == 409
    assert c.get(case).json() == d
    assert c.post(review + "/complete", json={"text": "ok"}).status_code == 403
    assert c.post(case + "/submit").json()["state"] == "REPORT_GENERATED"
    assert c.post(case + "/submit").status_code == 409
    login(c, "reviewer")
    assert len(c.get(p + "/reviews").json()) == 1
    assert c.post(review + "/comment", json={"text": "Thanks"}).status_code == 200
    assert (
        c.post(review + "/complete", json={"text": "Checked"}).json()["state"]
        == "REVIEWED"
    )
    assert c.get(case + "/report/json").json()["comments"][-1]["text"] == "Checked"
    data = c.get(case + "/report/pdf").content
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        assert "Drishti AI" in pdf[0].get_text() and "130" in pdf[0].get_text()
    assert c.get(p + "/analytics").json()["completed"] == 1


def test_conflict(c):
    d = post(c)
    ident = d["evidence"][0]["id"]
    d = file(c, "conflict.png").json()
    assert not d["valid"] and d["conflicts"][0]["status"] == "open"
    assert not d["calculations"] and "4850" in d["prompt"]
    d = post(c, "Meter WM1024 reading 4580 nahi, 4850 hai.", ident)
    assert d["valid"] and d["conflicts"][0]["history"]
    assert d["evidence"][0]["text"] == note and d["evidence"][0]["replaced_by"]
    assert not file(c, "clear.png").json()["valid"]


def test_blur_and_mismatch(c):
    post(c)
    d = file(c, "blur.png").json()
    assert "blurred" in d["prompt"] and not d["valid"]
    d = file(c, "mismatch.png", replaces=d["evidence"][-1]["id"]).json()
    assert "WM1029" in d["prompt"] and not d["valid"]


def test_document(c):
    d = file(c, "order.pdf", "document").json()
    m = d["evidence"][0]
    assert (
        not m["error"]
        and m["fields"]["previous_reading"] == 4450
        and m["pages"][0]["page"] == 1
    )
    assert m["fields"]["instructions"] and m["fields"]["assigned_task"]


def test_safety(c):
    d = post(c, "Is this equipment completely safe?")
    assert d["state"] == "ESCALATED" and "cannot certify" in d["prompt"]
    login(c, "reviewer")
    assert c.post(review + "/complete", json={"text": "Incomplete"}).status_code == 409
    assert (
        c.post(review + "/return", json={"text": "Check ID"}).json()["state"]
        == "CLARIFICATION_REQUIRED"
    )
    login(c)
    assert post(c)["comments"]


def test_missing_escalation(c):
    d = post(c, "WM1024 reading 125")
    assert not d["checks"][-1]["result"] and not d["calculations"]
    assert c.post(case + "/escalate").json()["state"] == "ESCALATED"


def test_audio_failure(c):
    d = file(c, "noisy.wav", "audio").json()
    m = d["evidence"][0]
    assert m["error"] and not m["text"] and m["file"]
    assert post(c, note, m["id"])["evidence"][-1]["replaces"] == m["id"]


def test_audio_mock(c, monkeypatch):
    monkeypatch.setattr(providers, "speech", lambda *a: note)
    d = file(c, "note.wav", "audio").json()
    assert not d["evidence"][0]["confirmed"] and "current_reading" not in d["values"]
    assert post(c, note, d["evidence"][0]["id"])["values"]["current_reading"] == 4580


def test_permissions(c):
    with Session(engine) as s:
        s.add(
            User(
                id="other",
                name="Other",
                role="worker",
                password=__import__("app.db", fromlist=["passwords"]).passwords.hash(
                    "test-only"
                ),
            )
        )
        s.commit()
    assert (
        c.post(p + "/login", json={"id": "other", "password": "invalid"}).status_code
        == 401
    )
    assert (
        c.post(p + "/login", json={"id": "other", "password": "test-only"}).status_code
        == 200
    )
    assert c.get(case).status_code == 404
    assert c.get(case + "/report/json").status_code == 404
    assert not c.get(p + "/tasks").json()


def test_invalid(c):
    assert (
        c.post(
            case + "/upload/image", files={"file": ("photo.png", b"junk")}
        ).status_code
        == 422
    )
    assert (
        c.post(
            case + "/upload/document", files={"file": ("order.pdf", b"%PDFbroken")}
        ).status_code
        == 422
    )


def test_fresh_demo(c):
    first = c.get(case).json()
    second = c.post(p + "/demo/start").json()
    assert first["id"] != second["id"] and first["order"] == second["order"]
    assert c.get(case).json() == first
    login(c, "reviewer")
    assert c.post(p + "/demo/start").status_code == 403
    assert c.get(case).status_code == 404


def test_scanned_document(c):
    with (
        pymupdf.open(ROOT / "sample_data/documents/order.pdf") as src,
        pymupdf.open() as scanned,
    ):
        image = src[0].get_pixmap(matrix=pymupdf.Matrix(2, 2))
        page = scanned.new_page()
        page.insert_image(page.rect, stream=image.tobytes())
        r = c.post(
            case + "/upload/document", files={"file": ("scan.pdf", scanned.tobytes())}
        )
    assert r.status_code == 200
    doc = r.json()["evidence"][0]
    assert doc["boxes"] and doc["pages"][0]["fields"]["meter_id"] == "WM1024"


def test_cloud_contract_mock(monkeypatch):
    import httpx

    def fake(url, **kwargs):
        req = httpx.Request("POST", url)
        if "sarvam" in url:
            assert kwargs["data"]["language_code"] == "hi-IN"
            return httpx.Response(200, json={"transcript": note}, request=req)
        assert "responseJsonSchema" in kwargs["json"]["generationConfig"]
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": '{"meter_id":"WM1024","current_reading":4580}'}
                            ]
                        }
                    }
                ],
                "usageMetadata": {"totalTokenCount": 600, "promptTokenCount": 500},
            },
            request=req,
        )

    monkeypatch.setattr(providers.httpx, "post", fake)
    monkeypatch.setattr(cfg, "sarvam_api_key", "mock")
    monkeypatch.setattr(cfg, "speech", "sarvam")
    monkeypatch.setattr(cfg, "gemini_usd_per_million_in", 1)
    monkeypatch.setattr(cfg, "gemini_usd_per_million_out", 2)
    assert (
        providers.speech(b"", "hi", {"name": "note.wav", "mime": "audio/wav"}) == note
    )
    m = {"mime": "image/png"}
    assert providers.vision(b"", m)["current_reading"] == 4580
    assert m["cost"] == 0.0007


def test_production_demo_disabled(c, monkeypatch):
    from app import main

    monkeypatch.setattr(main, "demo", False)
    c.post(p + "/logout")
    assert c.post(p + "/login", json={"id": "worker"}).status_code == 401
    assert c.post(p + "/login", json={"id": "reviewer"}).status_code == 401


@pytest.mark.parametrize(
    "value",
    [
        "4580",
        "४५८०",
        "4580 hai",
        "4580 m³",
        "4580 reading hai",
        "four five eight zero",
        "मीटर रीडिंग ४५८० है",
    ],
)
def test_short_reading(c, value):
    d = post(c, value)
    assert d["values"]["current_reading"] == 4580
    assert d["evidence"][0]["text"] == value
    assert [step["done"] for step in d["checklist"]] == [False, True, False, False]
    assert "meter ID" in d["prompt"]
    assert not d["valid"]
    assert not extract("4580")  # No implicit readings from unlabelled OCR.


def test_text_turns_and_photo(c):
    post(c, "4580")
    d = post(c, "WM1024")
    assert [step["done"] for step in d["checklist"]] == [True, True, False, False]
    assert "photo" in d["prompt"]
    assert c.get(case).json()["values"]["current_reading"] == 4580
    assert file(c, "clear.png").json()["calculations"] == {"Consumption": "130 m³"}


@pytest.mark.parametrize(
    "value",
    [
        "WM1024",
        "Previous reading 4580",
        "-4580",
        "4580.5",
        ".5",
        "4580 or 4850",
        "reading 4580 ya 4850",
        "maybe reading 4580",
        "hello",
        "reading for 580",
    ],
)
def test_not_an_unambiguous_reading(c, value):
    d = post(c, value)
    assert not d["checklist"][1]["done"]
    assert "current_reading" not in d["values"]


def test_ambiguous_edit_and_conflicting_note(c):
    d = post(c, "reading 4580 or 4850")
    assert d["issues"]
    d = post(c, "WM1024 4580", d["evidence"][0]["id"])
    assert not d["issues"] and d["values"]["current_reading"] == 4580
    d = post(c, "4850")
    assert d["conflicts"][0]["status"] == "open"
    assert "current_reading" not in d["values"]
