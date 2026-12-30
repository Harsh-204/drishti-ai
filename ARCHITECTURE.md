# Drishti AI architecture

Field evidence often arrives as partial notes, imperfect photos and work orders that disagree. A single plausible transcription can hide a wrong number. Drishti AI keeps the sources separate, tests their agreement and attaches a review decision to the resulting record.

## Components

```mermaid
flowchart LR
  W[Worker browser] --> G[Same-origin HTTPS gateway]
  R[Reviewer browser] --> G
  G --> UI[Static React app]
  G --> API[FastAPI and session checks]
  API --> DB[(PostgreSQL)]
  API --> S[(Private S3)]
  API --> P[Speech, OCR and PDF extraction]
  P -. Optional with consent .-> C[Sarvam or Gemini]
  P --> V[Typed task pack and deterministic checks]
  V --> DB
  DB --> D[WeasyPrint and JSON dossiers]
  D --> API
```

The browser captures audio with MediaRecorder and visualizes live samples through Web Audio. Uploads and processing run on the server, so a phone needs no model installation. The API can run behind an independent static host with an /api proxy. Development uses disk and SQLite. The server chooses its inference device independently of the worker's hardware.

## Data model

Users have worker or reviewer roles. Each work order references one user of each role. A work order has at most one inspection. Its versioned SQLAlchemy JSON aggregate contains a snapshot of the task pack, checklist, sources, transcript segments, extracted observations, checks, conflicts, clarifications, comments, escalations, calculated values, report identity and audit events. A revision column rejects stale concurrent writes. The application stores file keys in the aggregate and retrieves bytes through an ownership-checked route. Replacements point to the earlier source. Reports are generated from a consistent snapshot on demand.

This design avoids partial updates to a case. Large histories, high concurrency and cross-case analytics would benefit from normalized event and inference tables, pagination and a durable job queue. Media writes and the database transaction are separate. A failed commit can orphan a blob. Reconcile unreferenced objects before applying any lifecycle policy.

## Workflow

```mermaid
stateDiagram-v2
 TASK_ASSIGNED --> TASK_STARTED
 TASK_STARTED --> COLLECTING_OBSERVATIONS
 COLLECTING_OBSERVATIONS --> VALIDATING
 COLLECTING_OBSERVATIONS --> PROCESSING_EVIDENCE
 COLLECTING_EVIDENCE --> PROCESSING_EVIDENCE
 PROCESSING_EVIDENCE --> VALIDATING
 VALIDATING --> COLLECTING_EVIDENCE
 VALIDATING --> CLARIFICATION_REQUIRED
 CLARIFICATION_REQUIRED --> VALIDATING
 VALIDATING --> READY_FOR_REVIEW
 READY_FOR_REVIEW --> REPORT_GENERATED
 VALIDATING --> ESCALATED
 ESCALATED --> CLARIFICATION_REQUIRED
 REPORT_GENERATED --> CLARIFICATION_REQUIRED
 REPORT_GENERATED --> REVIEWED
```

Transient steps are audit events within a request. Completed turns persist. A worker can always request expert review while editing. A safety-related request detected in a note routes to the assigned reviewer. Review locks worker edits, and return unlocks them. Marking reviewed requires passing checks. Past conflicts and escalations remain in the audit record.

## Inference and assurance

- OpenCV measures focus by Laplacian variance along with luminance, contrast and size. EXIF orientation and CLAHE precede Tesseract recognition. Boxes are normalized to the image. The lowest digit-bearing word score is an uncalibrated OCR signal. A low score requests another image. It cannot establish truth.
- PyMuPDF reads selectable text, with page OCR when no text is present. Documents supply data only. Text is escaped in the report and never executed.
- Local multilingual Faster Whisper is loaded lazily and reused. Voice activity detection and browser noise suppression help with silence and interference. Audio is unconfirmed until a human checks the wording. A confirmed or edited transcript becomes a linked note.
- Optional Sarvam transcription and Gemini structured vision use timeouts. Cloud extraction can only propose values. The worker opts in from Settings. No automatic provider replay is performed on uncertain paid calls. The user can explicitly retry.
- The extractor normalizes common Hindi, English and mixed number sequences. Mandatory fields, agreement, the allowed comparison operators and integer subtraction are deterministic. Unknown confidence stays unknown. Clarification prompts come from the pack and specific discrepancies, with no free-form model control over decisions.

## Operations

Two concurrent media jobs per process, one local speech inference at a time, a five-second admission window and synchronous handlers running in FastAPI's thread pool bound initial resource use. Tune worker counts with measured CPU and RAM. Move inference to dedicated workers for larger traffic. Logs contain request ID, elapsed time and response status. API cost uses configured rates and provider tokens or decoded duration. No value is assumed for unavailable cloud pricing. Operational dashboards read assigned cases and include failed and superseded media.
