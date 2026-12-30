# Traceability to EY Techathon 7.0

Read against [Problem Statement 2](EY_Techathon_7.0_Problem_Statement_2.pdf), all four pages, repository revision 852436a. The official digital task pack is absent. The evidence below applies to our fictional example. Final conformity and a live competition demonstration require that pack. Test names refer to backend/tests/test_app.py or frontend/tests/workflow.spec.ts.

| Official criterion | Implementation and evidence | Status |
|---|---|---|
| p1, p2 · Guide the organizer-defined task and checklist | task_packs/water.json, workflow.assess, Inspection, test_change | PASS sample, BLOCKED official |
| p1 · Process speech, photos, forms and documents | providers.speech, media.ocr and document, test_document, test_report_review, evaluation/audio results | PASS sample, UNVERIFIED organizer forms |
| p1 · Extract and link required fields | extract.py, source IDs, page records, Explorer, test_mixed and test_report_review | PASS sample |
| p1 · Missing, unreadable, blurred and contradictory evidence | test_blur_and_mismatch, test_conflict, test_missing_escalation, browser workflow | PASS |
| p1 · Apply supplied validations and calculations | Pack, checks and integer difference, test_change and test_report_review | PASS sample, BLOCKED supplied rules |
| p1 · Maintain workflow state | db.Case, optimistic revision, history and browser reload | PASS |
| p1 · Display confidence and unresolved issues | OCR boxes and uncalibrated scores, transcript approval, visible missing items and source comparison | PASS sample |
| p1, p2 · Structured quality dossier and audit trail | Report preview, JSON and PDF, test_report_review and browser exports | PASS |
| p1, p3 · Escalate professional decisions without certification | Professional cue routing, explicit escalation, review gate and disclaimer, test_safety | PASS tested phrases, UNVERIFIED general phrasing |
| p2 · Demonstrate the prescribed task live or recorded | DEMO_SCRIPT.md and browser suite cover the fictional task | BLOCKED official demonstration |
| p2 · Two stress conditions including Indian language, accent, noise or accessibility | Hindi digits and code-mixed text, noisy synthetic English audio, actual blur, conflicts and missing photos | PASS for noise and blur, spoken Hindi UNVERIFIED |
| p2, p3 · Test, measure outcomes and safe failure | evaluation/results.json, test_audio_failure, provider mock labeled in tests | PASS with recorded recognition failures |
| p3 · No generic bot, search-only tool, invented observations, unauthorized training or certification | Guided state transitions, human confirmation, no training pipeline, generated fixtures, failed ASR and OCR stay unresolved | PASS by code review and sample tests |
| p4 · Outcome quality 25% | Ready decision, blocked submissions, reviewer workflow and dossier | PASS synthetic cases |
| p4 · Indian speech 20% | Hindi and auto language options, multilingual Whisper, optional Sarvam | UNVERIFIED Indian field audio |
| p4 · Reliability and safe failure 15% | Correction chains, human review and refusal paths | PASS tested examples |
| p4 · Technical execution 15% | Modular client, API, database, storage and explicit transitions | PASS native stack, see TEST_RESULTS.md for Docker |
| p4 · Evidence and evaluation 10% | Versioned labels, raw baseline, held-out split and failed cases | PASS limited synthetic study |
| p4 · Latency and cost 10% | Per-call duration and estimated API charges, operational analytics | PASS local API cost, UNVERIFIED hosting and cloud fees |
| p4 · Billion voices reality test 5% | Novel IDs on a shared display layout | BLOCKED unseen organizer scenario |

## Replace the demonstration pack

1. Copy task_packs/water.json to a new file. Set an immutable ID and version. Translate required steps into source and fields entries. A single photo may satisfy multiple steps. Provide one English and Hindi prompt per step in order.
2. Declare required and optional fields in fields. Required fields go in required_fields. Supported field types are integer, id and text. Comparison operators are gte, gt, eq and lte. Calculations subtract right from left using whole numbers. An undefined field or unknown operator fails startup. Never load executable expressions.
3. Configure escalation terms, report title, assignment data and source requirements. Set PACK_FILE to the filename and restart. Existing inspections retain snapshots. New inspections use the selected version. Rebuild containers to include the new file.
4. Implement and test additional extraction adapters in app/extract.py and app/media.py for new formats. The current ID pattern, document completeness, meter UI labels, unit and photo field checks are domain specific. Extend trusted code for any new operator. Replacing JSON alone cannot implement an unrelated domain.
5. Import authorized assignments, remove the demonstration accounts, obtain consent, relabel authorized test evidence and rerun the test and evaluation commands. Compare the organizer's actual scoring rules and update this matrix.
