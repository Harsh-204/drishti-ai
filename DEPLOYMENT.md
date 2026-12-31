# Deploy Drishti AI

## Vercel frontend

Import the GitHub repository with production branch `main`. Leave Root Directory at the repository root or select `frontend`. Each directory has its own `vercel.json` that installs dependencies from the frontend lockfile, runs the production build and publishes only the generated Vite output. Leave dashboard command overrides disabled. The app uses hash routing.

After changing project settings, create a new deployment from the latest commit on `main`. Open the production domain after the new build is Ready. The home page should reference compiled JavaScript under `/assets/`. An older deployment URL stays tied to its original build.

Both Vercel configurations proxy `/api/*` and `/health` to the shared Drishti AI demo on Render. Use fictional samples only. Demo data is shared and may be lost on restart. Before deploying a fork or a private instance, change both destinations in both files to your own backend. Check that `/health` and `/api/v1/system/status` return JSON through the Vercel domain. Keep secrets on the API service.

## Local and Windows 11

The simplest Windows workflow uses Docker Desktop with Linux containers and the WSL 2 engine. Install Git and Docker Desktop, open PowerShell in the checkout and run

```powershell
Copy-Item .env.example .env
docker compose config --quiet
docker compose up --build
```

Skip the copy if .env already exists. Visit http://localhost:3000. Check services with `docker compose ps`. Stop with `docker compose down`. Named database and evidence volumes persist. For native development run the README commands inside Ubuntu on WSL 2. Browser capture requires localhost or HTTPS and user permission. Upload and text entry work without media permissions.

## Configuration

No external credentials are required for native development. Both package managers have lockfiles. The root .env is read by the Python application. Compose explicitly forwards only its listed keys. Keep .env, model files and evidence out of version control. The sample Compose database relies on isolated network trust and is for development only.

| Variable | Effect |
|---|---|
| ENVIRONMENT, SECRET_KEY | Set production and a persistent high-entropy random secret of at least 32 characters. This disables sample login and seeding and requires HTTPS cookies |
| DATABASE_URL | SQLAlchemy postgresql+psycopg URL. Use a TLS-enabled managed endpoint and a dedicated role |
| BUCKET, S3_ENDPOINT | Private bucket and optional S3-compatible URL. Use workload identity or the AWS SDK credential chain. Blank bucket uses disk |
| PACK_FILE, RETENTION_DAYS | Filename under task_packs and days after review before cleanup eligibility |
| SPEECH | whisper, sarvam or off. With off, files can be preserved and transcribed by a worker |
| WHISPER_MODEL, WHISPER_DEVICE | Multilingual model name or CTranslate2 directory, and cpu or cuda. Compose uses DOCKER_WHISPER_MODEL |
| SARVAM_API_KEY, SARVAM_MODEL | Required for Sarvam speech. Review current input format and duration limits |
| GEMINI_API_KEY, GEMINI_MODEL | Optional vision fallback for clear photos without extracted fields |
| SARVAM_USD_PER_MINUTE, GEMINI_USD_PER_MILLION_IN, GEMINI_USD_PER_MILLION_OUT | Supply current contracted rates. Unknown rates stay unavailable |
| ORIGINS | Comma-separated exact browser origins for CORS. Prefer same-origin routing |
| MIN_WIDTH, MIN_FOCUS, MIN_CONTRAST, MIN_LIGHT, MAX_LIGHT | Pixel and grayscale thresholds to validate against representative photos |

The worker must enable cloud processing in Settings before a configured external provider receives media. Key presence alone never indicates a successful inference test. Consult the [Sarvam speech contract](https://docs.sarvam.ai/api-reference-docs/speech-to-text/transcribe), [Gemini content API](https://ai.google.dev/api/generate-content) and [structured output schema](https://ai.google.dev/gemini-api/docs/structured-output). No hosted provider has been exercised with live keys in this build.

## Model setup

Tiny multilingual is a reproducible smoke-test default. Evaluate larger multilingual checkpoints, GPU inference and Indian speech services with approved recordings and budget before selecting production settings. Do not assume thresholds transfer across models. From backend, warm the cache on a connected host with

```sh
uv run python -c 'from app.providers import model; model()'
```

For an offline service provision a local compatible model directory, set WHISPER_MODEL to that path and mount it read-only. The development container keeps Hugging Face downloads on the evidence volume. Use a CUDA-compatible base image, CTranslate2 runtime libraries and GPU scheduling for cuda. Speech recognition runs server-side.

## Managed cloud path

1. Provision a private PostgreSQL database named drishti_ai on Supabase or another provider. Use a direct or session-compatible connection, verify TLS and percent-encode URL credentials. Configure backups and least privilege. Use an empty database for production. Never promote demo data.
2. Provision a private S3-compatible bucket with blocked public access, encryption, audited IAM permissions and regional data controls. Limit the service role to required object operations. Set a retention policy that accounts for historical versions, backups and failed transactions.
3. Build from the repository root with `docker build -f backend/Dockerfile -t drishti-ai-backend .` using BuildKit. Configure a Render Docker service or AWS service with root context, port 8100, health path /health, environment secrets and adequate memory. Run Alembic migrations once before scaling. The supplied entry point runs migrations on boot, so switch replicas to the Uvicorn command alone after a separate release migration. Use an HTTPS reverse proxy, rate limits, 16 MB request limit and timeouts covering inference. Do not expose Uvicorn directly.
4. From backend inside the configured environment provision accounts and work orders using the management CLI. The CLI prompts for passwords and stores Argon2 hashes. Use URL-safe unique IDs.

```sh
python -m app.manage user worker01 worker "Assigned worker"
python -m app.manage user reviewer01 reviewer "Assigned reviewer"
python -m app.manage order WO-2000 worker01 reviewer01 "Sample site" WM2000 4450
```

5. For Vercel or equivalent select frontend, run npm ci and npm run build, publish dist and rewrite /api/:path* to the backend's /api/:path*. Preserve the session cookie, request headers and response downloads. Hash routes require no fallback rewrite. Serve the static domain over HTTPS, test both roles and restrict direct backend access. Alternatively serve frontend/dist from FastAPI as in the native build.
6. Review purge candidates with `python -m app.manage purge`. After retention approval schedule `python -m app.manage purge --apply` to delete eligible reviewed cases, including their work orders and referenced files. Reconcile orphan objects separately. Protect reports after download. Staff access, deletion requests, audit retention and data residency need operator policies.
7. Before launch verify provider failover behavior, TLS, production-only auth, backups and restore, cross-tenant isolation, monitoring, cost limits and latency under concurrent load. No infrastructure is created by these instructions.
