# Verification and acceptance

**Scope.** This is a working sample implementation. The four-page EY problem statement was reviewed. The organizer-issued digital task pack, production hosting, private S3 and live Sarvam and Gemini credentials were unavailable.

## Executed checks

| Check | Result |
|---|---|
| Backend · Python 3.12, uv run python -m pytest -q | 41 passed in 25.58 s. Includes explicit speech and provider contract mocks, plus actual OpenCV, Tesseract, PDF OCR and SQL persistence |
| Ruff and ESLint | Passed |
| TypeScript and Vite production build | Passed. Entry chunk about 586 kB before compression, with a Vite size warning |
| npm test · Playwright on Chromium | 4 passed in 1.3 min. Typed readings, reload, corrections, Hindi guidance, photo matching, full review workflow and synthetic microphone controls. Speech provider disabled in browser tests. |
| Responsive review | 390×844, 768×1024, 1366×768 and 1920×1080. Inspected screenshots, asserted no horizontal overflow. Main browser workflow reported no console errors, page exceptions or failed HTTP responses |
| SQLite | Fresh Alembic upgrade and schema check passed. API tests cover seeding and persistence |
| PostgreSQL | Separate local PostgreSQL 16 smoke test passed. Alembic upgrade and schema comparison, seeded login, new demo, write and read through the API. No managed service was provisioned |
| Speech and image inference | Actual Faster Whisper and Tesseract executed outside the mocked tests. See evaluation/benchmark_report.md for misses |
| Cloud preview | Native Uvicorn + built client served on port 3000. Non-loopback checks returned the application title, health and OpenAPI specification |
| Docker | Compose configuration validated. Frontend and backend images built with ephemeral Cloud proxy CA mounts. The backend build preceded the last scan and PDF formatting adjustments. An isolated backend container failed to start because the VFS driver exhausted Cloud disk during layer copying. Removed the stale backend image and temporary build cache. Full three-service startup remains unverified |
| CI | Workflow committed locally. No remote GitHub Actions execution |

The browser test initially matched two copies of a document name. It now targets the exact filename. It also exposed an invalid submission body, which was fixed. The scanned PDF test exposed white margins triggering a camera exposure rule. Document quality now uses the printed region and contrast. All affected tests were rerun.

## Final checklist

PASS denotes tested or directly inspected behavior within the stated scope. FAIL records a measured miss. BLOCKED indicates an unavailable dependency. UNVERIFIED identifies work without an end-to-end execution.

| Criterion | Result | Evidence or boundary |
|---|---|---|
| Repository contains source code | PASS | Client, server, fixtures, configs, docs and tests |
| Frontend starts | PASS | Vite and production assets |
| Backend starts | PASS | Uvicorn and health |
| Frontend production build | PASS | TypeScript and Vite |
| Database initializes | PASS | SQLite and PostgreSQL 16 |
| Authentication | PASS | Demo login, password verification and rejection |
| Worker and reviewer permissions | PASS | Access and role tests |
| Inspection creation | PASS | New case and fresh sample tests |
| Microphone recording | PASS | Chromium synthetic device, pause, resume, stop and recovery |
| Speech recognition executes | PASS | Real audio decoded and transcribed, ID extracted |
| Spoken reading correctness | FAIL | Both English samples missed the current reading |
| Hindi and Hinglish handling | PASS | Typed number and mixed-text cases |
| Spoken Hindi or Hinglish accuracy | UNVERIFIED | No representative recorded speech corpus |
| Image upload | PASS | Real multipart uploads |
| Camera capture | UNVERIFIED | Rear-camera input implemented. No physical camera test |
| OCR reads visible values | PASS | Clear synthetic cards |
| Blur detection | PASS | Gaussian blur rejected |
| Document processing | PASS | Text and scanned PDFs |
| Missing evidence | PASS | Blocked submission |
| Cross-modal contradictions | PASS | Note vs photo and ID vs order |
| Corrections preserve previous observations | PASS | Linked replacements and conflict history |
| Configurable validation rules | PASS | Pack version switch and invalid operator test |
| Refresh recovery | PASS | Browser reload |
| Escalation | PASS | Safety prompt and missing evidence |
| Source access | PASS | Authorized file read and source dialogs |
| PDF and JSON downloads | PASS | Browser exports and sample artifacts |
| Reviewer feedback | PASS | Comments, return and completion |
| Evaluation harness | PASS | JSON, CSV and benchmark report |
| Automated tests | PASS | 41 backend and 4 browser tests |
| Mobile layout | PASS | Emulated phone navigation and screenshots |
| Browser console | PASS | No known critical errors in tested workflow |
| No canned AI results | PASS | Code review and real inference on generated data |
| No fabricated performance metrics | PASS | Actual results and unavailable metrics identified |
| No API credentials committed | PASS | Staged project inspection and ignored secrets |
| Docker configuration | PASS | Compose validation and image builds as qualified above |
| Full Docker launch | BLOCKED | Cloud VFS disk limit |
| Installation instructions | PASS | README and DEPLOYMENT.md. Windows execution unverified |
| Official requirements mapped | PASS | REQUIREMENTS.md |
| Official task pack compliance | BLOCKED | Digital task pack absent |
