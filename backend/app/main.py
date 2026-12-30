import json
import logging
import shutil
import time
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError
from starlette.middleware.sessions import SessionMiddleware

from . import providers
from .db import Case, Job, User, db, init, pack, passwords
from .media import evidence
from .report import pdf
from .settings import ROOT, cfg, demo
from .workflow import Pack, assess, event, now, professional, state, uid


@asynccontextmanager
async def lifespan(app):
    init()
    yield


app = FastAPI(title="Drishti AI", version="1.0", lifespan=lifespan)
api = APIRouter(prefix="/api/v1")
app.add_middleware(
    SessionMiddleware,
    secret_key=cfg.secret_key,
    session_cookie="drishti_ai",
    max_age=28800,
    same_site="lax",
    https_only=not demo,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cfg.origins.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Drishti"],
)
log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def metadata(request, call_next):
    key = uid()
    start = time.monotonic()
    if request.method == "POST" and request.headers.get("X-Drishti") != "1":
        return JSONResponse({"detail": "Missing application header"}, 403)
    if int(request.headers.get("content-length", 0)) > 16000000:
        return JSONResponse({"detail": "Max 15 MB"}, 413)
    res = await call_next(request)
    res.headers.update(
        {
            "X-Request-ID": key,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        }
    )
    log.info(
        json.dumps(
            dict(
                request=key,
                status=res.status_code,
                ms=round((time.monotonic() - start) * 1000),
            )
        )
    )
    return res


@app.exception_handler(StaleDataError)
@app.exception_handler(IntegrityError)
async def stale(request, exc):
    return JSONResponse({"detail": "Record changed. Refresh and retry."}, 409)


DB = Annotated[Session, Depends(db)]


def user(request: Request, s: DB):
    u = s.get(User, request.session.get("id", ""))
    if not u:
        raise HTTPException(401, "Sign in first")
    return u


U = Annotated[User, Depends(user)]


def profile(u):
    return dict(name=u.name, role=u.role, id=u.id)


def owned(s, u, id):
    j = s.get(Job, id)
    if not j or getattr(j, u.role) != u.id:
        raise HTTPException(404, "Work order unavailable")
    return j


def case(s, u, id):
    owned(s, u, id)
    c = s.get(Case, id)
    if not c or (u.role == "reviewer" and not c.data["sent"]):
        raise HTTPException(404, "Inspection unavailable")
    return c


def store(s, c, d):
    c.data = d
    s.commit()
    return d


@app.get("/health")
def health(s: DB):
    s.execute(text("select 1"))
    return {"status": "ok"}


@api.get("/system/status")
def status(request: Request, s: DB):
    u = s.get(User, request.session.get("id", ""))
    return dict(
        user=profile(u) if u else None,
        demo=demo,
        pack=pack(),
        ocr=bool(shutil.which("tesseract")),
        speech=cfg.speech,
        model=Path(cfg.whisper_model).name
        if cfg.speech == "whisper"
        else cfg.sarvam_model,
        gemini=bool(cfg.gemini_api_key),
        sarvam=bool(cfg.sarvam_api_key),
        retention=cfg.retention_days,
        storage="S3" if cfg.bucket else "Server disk",
    )


class Login(BaseModel):
    id: str = Field(max_length=80)
    password: str = Field(default="", max_length=256)


@api.post("/login")
def login(body: Login, s: DB, request: Request):
    u = s.get(User, body.id)
    if not u or not (
        (demo and not u.password and u.id in ("worker", "reviewer"))
        or (u.password and passwords.verify(body.password, u.password))
    ):
        raise HTTPException(401, "Invalid credentials")
    request.session.clear()
    request.session["id"] = u.id
    return profile(u)


@api.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


def orders(s, u):
    return s.scalars(select(Job).where(getattr(Job, u.role) == u.id).order_by(Job.id))


@api.get("/tasks")
@api.get("/reviews")
def tasks(s: DB, u: U):
    items = []
    for j in orders(s, u):
        c = s.get(Case, j.id)
        if u.role == "reviewer" and (not c or not c.data["sent"]):
            continue
        d = c.data if c else {}
        items.append(
            dict(
                id=j.id,
                **j.details,
                state=d.get("state", "TASK_ASSIGNED"),
                last=d.get("audit", [None])[-1],
                name=d.get("pack", {}).get("name", pack().name),
                worker=j.worker,
                reviewer=j.reviewer,
            )
        )
    return items


@api.post("/tasks/{id}/start")
def begin(id: str, s: DB, u: U):
    if u.role != "worker":
        raise HTTPException(403)
    j = owned(s, u, id)
    if c := s.get(Case, id):
        return c.data
    d = dict(
        brand="Drishti AI",
        tagline="See. Verify. Resolve.",
        report_id="DR-" + uid(),
        id=id,
        pack=pack().model_dump(),
        worker=profile(u),
        reviewer=profile(s.get(User, j.reviewer)),
        order=j.details,
        started=now(),
        audit=[],
        evidence=[],
        conflicts=[],
        comments=[],
        escalations=[],
        state="TASK_ASSIGNED",
        sent=False,
        disclaimer="For expert review only. OCR and speech may be incorrect. This dossier does not certify professional conclusions.",
    )
    event(d, u.id, "TASK_STARTED")
    assess(d, u.id)
    c = Case(id=id, data=d)
    s.add(c)
    s.commit()
    return d


@api.post("/demo/start")
def new_demo(s: DB, u: U):
    if not demo or u.id != "worker":
        raise HTTPException(403)
    template = owned(s, u, "WO-1024")
    if not s.get(Case, template.id):
        return begin(template.id, s, u)
    j = Job(
        id="DEMO-" + uid()[:8],
        worker=u.id,
        reviewer=template.reviewer,
        details=template.details,
    )
    s.add(j)
    s.flush()
    return begin(j.id, s, u)


@api.get("/inspections/{id}")
def detail(id: str, s: DB, u: U) -> dict:
    return case(s, u, id).data


def edit(s, u, id):
    c = case(s, u, id)
    if u.role != "worker" or c.data["state"] in [
        "ESCALATED",
        "REPORT_GENERATED",
        "REVIEWED",
    ]:
        raise HTTPException(409, "This inspection is locked for review.")
    return c, deepcopy(c.data)


def escalate(d, u, reason):
    d["escalations"].append(dict(time=now(), reason=reason, actor=u.id))
    d["sent"] = True
    state(d, "ESCALATED")
    d["prompt"] = d["prompt_hi"] = (
        "An authorized expert must assess this case. Drishti AI cannot certify professional conclusions."
    )


def source(d, key):
    for e in d["evidence"]:
        if e["id"] == key:
            return e
    raise HTTPException(404, "Unknown evidence")


def add(s, c, d, u, m, replaces):
    if any(
        e["digest"] == m["digest"] and not e.get("replaced_by") and e["id"] != replaces
        for e in d["evidence"]
    ):
        raise HTTPException(409, "Duplicate evidence already attached.")
    if replaces:
        old = source(d, replaces)
        if old.get("replaced_by") or (
            old["kind"] != m["kind"]
            and not (old["kind"] == "audio" and m["kind"] == "note")
        ):
            raise HTTPException(409, "Replace with the same evidence type.")
        old["replaced_by"] = m["id"]
        m["replaces"] = replaces
        if old["kind"] == "audio" and m["kind"] == "note":
            m["confidence"] = "Transcript confirmed by worker"
    m["observations"] = [
        dict(
            id=uid(),
            inspection=d["id"],
            evidence=m["id"],
            field=key,
            value=value,
            method=m["provider"],
            version=m["model"],
            time=m["time"],
            confidence=m["confidence"],
            confirmed=m["confirmed"],
            pages=[p["page"] for p in m.get("pages", []) if key in p["fields"]],
        )
        for key, value in m["fields"].items()
    ]
    d["evidence"].append(m)
    event(
        d,
        u.id,
        "Evidence recorded",
        m["id"] + (" replaces " + replaces if replaces else ""),
    )
    assess(d, u.id)
    if m["kind"] in ["audio", "note"] and professional(
        m["text"], Pack.model_validate(d["pack"])
    ):
        escalate(d, u, "Professional assessment requested")
    return store(s, c, d)


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    replaces: str = ""


@api.post("/inspections/{id}/observations")
@api.post("/inspections/{id}/clarify")
def note(id: str, body: Note, s: DB, u: U):
    c, d = edit(s, u, id)
    m = evidence("note", "Field note", body.text.strip().encode())
    if not m["text"]:
        raise HTTPException(422, "Add an observation")
    return add(s, c, d, u, m, body.replaces)


@api.post("/inspections/{id}/upload/{kind}")
def upload(
    id: str,
    kind: Literal["image", "audio", "document"],
    file: UploadFile,
    s: DB,
    u: U,
    replaces: str = "",
    language: Literal["auto", "en", "hi"] = "auto",
    cloud: bool = False,
):
    c, d = edit(s, u, id)
    data = file.file.read(15000001)
    if len(data) > 15000000:
        raise HTTPException(413, "Max 15 MB")
    if cfg.speech == "sarvam" and kind == "audio" and not cloud:
        raise HTTPException(422, "Enable cloud processing in Settings or type a note.")
    from hashlib import sha256

    digest = sha256(data).hexdigest()
    if any(
        e["digest"] == digest and e["id"] != replaces and not e.get("replaced_by")
        for e in d["evidence"]
    ):
        raise HTTPException(409, "Duplicate evidence already attached.")
    if replaces:
        prior = source(d, replaces)
        if prior.get("replaced_by") or prior["kind"] != kind:
            raise HTTPException(409, "Choose the current evidence of the same type.")
    state(d, "PROCESSING_EVIDENCE")
    if not providers.slots.acquire(timeout=5):
        raise HTTPException(503, "Busy. Retry shortly.")
    try:
        m = evidence(
            kind, Path(file.filename or kind).name[:120], data, language, cloud
        )
    except (OSError, RuntimeError, ValueError, OverflowError, TypeError):
        raise HTTPException(
            422,
            "Invalid or unsupported media. Use JPG, PNG, up to 8 PDF pages or 90 seconds of audio.",
        ) from None
    finally:
        providers.slots.release()
    return add(s, c, d, u, m, replaces)


@api.get("/inspections/{id}/files/{key}")
def files(id: str, key: str, s: DB, u: U, processed: bool = False):
    m = source(case(s, u, id).data, key)
    ref = m.get("processed" if processed else "file")
    if not ref:
        raise HTTPException(404)
    return Response(
        providers.read(ref),
        media_type="image/png" if processed else m["mime"],
        headers={
            "Content-Security-Policy": "default-src 'none'; frame-ancestors 'self'"
        },
    )


@api.get("/samples/{name}")
def sample(name: str, u: U):
    if not demo:
        raise HTTPException(404)
    for folder in ["images", "audio", "documents"]:
        path = ROOT / "sample_data" / folder / name
        if path.is_file() and path.suffix in (".png", ".wav", ".pdf"):
            return FileResponse(path)
    raise HTTPException(404)


@api.post("/inspections/{id}/{action}")
def submit(
    id: str,
    action: Literal["validate", "submit", "escalate"],
    u: U,
    s: DB,
    body: Note | None = None,
):
    c, d = edit(s, u, id)
    assess(d, u.id)
    if action == "submit":
        if not d["valid"]:
            raise HTTPException(409, "Resolve outstanding checks or escalate.")
        d["sent"] = True
        state(d, "REPORT_GENERATED")
        d["prompt"] = d["prompt_hi"] = "Awaiting expert review."
    if action == "escalate":
        escalate(d, u, body.text if body else "Expert assistance requested")
    event(d, u.id, action)
    return store(s, c, d)


@api.post("/reviews/{id}/{action}")
def review(
    id: str, action: Literal["comment", "complete", "return"], body: Note, u: U, s: DB
):
    if u.role != "reviewer":
        raise HTTPException(403)
    c = case(s, u, id)
    d = deepcopy(c.data)
    if d["state"] not in ["ESCALATED", "REPORT_GENERATED"]:
        raise HTTPException(409, "Outside review queue")
    if not body.text.strip():
        raise HTTPException(422, "Enter feedback")
    d["comments"].append(dict(time=now(), actor=u.id, text=body.text, action=action))
    if action == "complete":
        if not d["valid"]:
            raise HTTPException(409, "Return for corrections before closing")
        state(d, "REVIEWED")
        d["prompt"] = d["prompt_hi"] = "Documentation reviewed. See reviewer feedback."
    if action == "return":
        state(d, "CLARIFICATION_REQUIRED")
        d["prompt"] = d["prompt_hi"] = body.text
    event(d, u.id, action, body.text)
    return store(s, c, d)


@api.get("/inspections/{id}/report/{fmt}")
def report(id: str, fmt: Literal["json", "pdf"], s: DB, u: U):
    d = deepcopy(case(s, u, id).data)
    d["generated"] = now()
    headers = {"Content-Disposition": f'attachment; filename="Drishti-AI-{id}.{fmt}"'}
    if fmt == "pdf":
        return Response(pdf(d), media_type="application/pdf", headers=headers)
    return JSONResponse(d, headers=headers)


@api.get("/analytics")
def analytics(s: DB, u: U):
    ds = [
        s.get(Case, t["id"]).data for t in tasks(s, u) if t["state"] != "TASK_ASSIGNED"
    ]
    media = [e for d in ds for e in d["evidence"] if e["kind"] != "note"]
    conflicts = [c for d in ds for c in d["conflicts"]]
    return dict(
        total=len(ds),
        completed=sum(d["state"] == "REVIEWED" for d in ds),
        escalated=sum(bool(d["escalations"]) for d in ds),
        missing=sum(bool(d["missing"]) for d in ds),
        detected=len(conflicts),
        resolved=sum(c["status"] == "resolved" for c in conflicts),
        latency=round(sum(e["latency"] for e in media) / len(media)) if media else None,
        cost=sum(e["cost"] for e in media)
        if all(e["cost"] is not None for e in media)
        else None,
        quality=[
            {
                "name": label,
                "count": sum(
                    bool(e["error"]) == error for e in media if "quality" in e
                ),
            }
            for label, error in [("Readable", False), ("Needs attention", True)]
        ],
    )


app.include_router(api)
dist = ROOT / "frontend/dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
