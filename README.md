<p align="center"><img src="frontend/public/drishti.svg" width="66" alt="Drishti AI eye and verification mark"></p>

# Drishti AI
**See. Verify. Resolve.**

A voice and vision copilot for field workers. Built for [EY Techathon 7.0, Challenge II](EY_Techathon_7.0_Problem_Statement_2.pdf). The water meter inspection is a fictional exercise. EY's digital task pack has not been supplied.

A worker can record a spoken note, photograph a meter and upload a work order. Drishti AI shows where each reading came from and asks for a correction when the sources disagree. A reviewer can request another photo, examine the original evidence or mark documentation reviewed. The system never certifies equipment safety.

[![Example inspection](docs/inspection-1366.png)](docs/inspection-1366.png)

## Run locally

With Docker Desktop or Docker Engine and Compose v2, from the repository root run

```sh
docker compose up --build
```

Open [the app](http://localhost:3000). Compose is a **development** configuration. It starts an internal PostgreSQL service with trust authentication on an isolated network. Keep it private. No API key is needed. The first transcription downloads a multilingual Faster Whisper model. Internet access and a writable model cache are required for the first load.

For a native install use Python 3.12, uv, Node 24, Tesseract 5, Pango, DejaVu and Noto Devanagari fonts. On Debian install tesseract-ocr, libpangoft2-1.0-0, fonts-dejavu-core and fonts-noto-core. Run these commands from the root.

```sh
cd frontend
npm ci
npm run build
cd ../backend
uv sync --frozen --python 3.12
uv run uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-access-log
```

Open [the native app](http://localhost:8100), [OpenAPI](http://localhost:8100/docs) or [health](http://localhost:8100/health). For hot reload also run `cd frontend && npm run dev` from the root and visit http://localhost:5173. The Vite proxy forwards /api to port 8100. Native development creates SQLite automatically. Do not apply the initial migration on top of an already auto-created demo schema.

## Try it in three minutes

1. Select **Try sample task**. On first use this starts WO-1024. Subsequent sessions start a separate fictional inspection. Use **Sign in → Continue as demo worker** to resume from the dashboard. Demo roles share data. Use fictional material only.
2. Type `4580` and press **Bhejein** or Enter. Check the saved reading and the **Agla step** prompt, then send `WM1024` for this sample. You can also send both together as `WM1024 4580`, or record and confirm a voice transcript. If a reading was saved as plain text in an older session, open the note and select **Save correction** to process it again.
3. Choose **Use sample evidence → Clear display**. The prior reading is 4450. Consumption becomes 130 m³ only after all checks pass. Try the blurred or conflicting versions on a fresh sample. Open a source to correct a note or replace a photo.
4. Preview the report, download PDF or JSON and submit. Alternatively, escalate an unresolved case. Sign out and use **Reviewer access → Continue as demo reviewer**. Select the case and enter feedback before returning or completing it.

[Three-minute script and 12 scenarios](DEMO_SCRIPT.md) · [Sample dossier](docs/Drishti-AI-sample.pdf) · [Screenshots](docs)

## Project map

| Location | Responsibility |
|---|---|
| frontend/src | React, TypeScript, TanStack Query, Router, Radix dialogs, Tailwind and custom CSS, Motion, Recharts, React Hook Form and Zod |
| backend/app | FastAPI, SQLAlchemy, workflow, extraction, speech and vision adapters, storage and dossiers |
| backend/migrations | Alembic schema for new managed databases |
| task_packs | Versioned checklist, source requirements, prompts and rules |
| sample_data and scripts | Synthetic fixtures, labels and card generator |
| evaluation | Recorded results, separate from operational analytics |
| .github/workflows | Build, lint and regression checks |

## Verify

```sh
cd backend
uv run ruff check .
uv run python -m pytest -q
uv run python evaluate.py
cd ../frontend
npm run lint
npm run build
npx playwright install chromium
npm test
```

The browser suite starts a fresh backend on 8173. It writes screenshots under docs and uses synthetic browser media. Evaluation runs local speech and OCR. Keep the model cache ready or allow a first download.

## Engineering notes

- [Architecture and workflow](ARCHITECTURE.md) · [API](API_DOCUMENTATION.md) · [Cloud deployment, Windows and model setup](DEPLOYMENT.md)
- [Requirements and task pack replacement](REQUIREMENTS.md) · [Implementation status](IMPLEMENTATION_STATUS.md)
- [Evaluation protocol](EVALUATION.md) · [Benchmark results](evaluation/benchmark_report.md) · [Tests and acceptance](TEST_RESULTS.md)
- [Limitations and privacy](LIMITATIONS.md) · [Presentation and judge questions](docs/PITCH.md)
