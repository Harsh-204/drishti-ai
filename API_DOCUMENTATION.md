# Drishti AI API

FastAPI publishes /docs and /openapi.json on the native backend. /health checks database connectivity. All following paths use /api/v1. The JSON login route sets a signed HTTP-only, same-site session cookie with an eight-hour lifetime. Use the same origin with credentials and send **X-Drishti** with value **1** on POST. Session ownership is enforced on the server.

| Method and path | Use |
|---|---|
| GET /system/status | Session, active pack, provider configuration and storage type |
| POST /login, /logout | Supply id and password to log in. Worker and reviewer IDs can omit the password only for seeded development accounts |
| GET /tasks, /reviews | Assigned work orders or review-visible cases |
| POST /tasks/{id}/start, /demo/start | Start or resume a case, or start a fresh fictional example |
| GET /inspections/{id} | Aggregate with evidence metadata, normalized notes, conflicts, validation, checklist and audit history |
| POST /inspections/{id}/observations or /clarify | Supply text and optionally replaces with the evidence ID being corrected |
| POST /inspections/{id}/upload/{kind} | Multipart file field. Kinds are image, document and audio. Query parameters include language (auto, hi, en), cloud and replaces |
| GET /inspections/{id}/files/{key} | Original bytes by evidence ID. Add processed=true for enhanced images |
| POST /inspections/{id}/validate, /submit, /escalate | Validate or submit with an empty body. For escalation send a text reason |
| GET /inspections/{id}/report/pdf or /report/json | Download the current snapshot, including unresolved issues |
| POST /reviews/{id}/comment, /return, /complete | Assigned reviewer supplies text feedback |
| GET /analytics | Operational summary scoped to accessible cases |
| GET /samples/{name} | Signed-in demo fixture download |

Example on native development

```sh
url=http://localhost:8100/api/v1
jar=$(mktemp)
curl -c "$jar" -H 'Content-Type: application/json' -H 'X-Drishti: 1' -d '{"id":"worker"}' "$url/login"
curl -b "$jar" -H 'X-Drishti: 1' -X POST "$url/tasks/WO-1024/start"
curl -b "$jar" -H 'X-Drishti: 1' -H 'Content-Type: application/json' -d '{"text":"WM1024 reading 4580"}' "$url/inspections/WO-1024/observations"
curl -b "$jar" -H 'X-Drishti: 1' -F file=@sample_data/images/clear.png "$url/inspections/WO-1024/upload/image"
```

The case response includes state, valid, prompt, facts, checks, missing, issues, calculations and original evidence references. A successful upload may contain an extraction error. Inspect evidence.error before acting. An unavailable provider leaves the uploaded recording accessible. Validation failure blocks submission with 409. Other responses include 401 for sign-in, 403 for prohibited operations, 404 for inaccessible records, 413 for size limits, 422 for invalid payloads and 503 for a busy worker queue. Normal API responses include X-Request-ID. Never put private material in URLs.
