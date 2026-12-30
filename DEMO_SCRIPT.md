# Three-minute demonstration

Use only fictional evidence. Have a worker and a reviewer browser profile ready. Warm local speech first and check microphone permissions. Use a new sample for each independent branch.

| Time | Live action and narration |
|---|---|
| 0:00–0:20 | Open the home page. A worker must match an assigned meter, a spoken note and a photo before an expert reviews the work. |
| 0:20–0:45 | Choose Try sample task. Say “Meter number WM ek zero do chaar hai aur reading four five eight zero hai.” Inspect what Whisper actually heard. Correct mistakes and confirm. If speech fails, show the retained clip and type the note. |
| 0:45–1:10 | Choose Use sample evidence and Clear display. Open the photo, examine the OCR boxes and point to 4580 minus 4450, or 130 m³. |
| 1:10–1:35 | Open the clear source. Replace it with sample_data/images/blur.png. Show that the display requirement reopens and submission is disabled. |
| 1:35–2:05 | Choose Conflicting display. It replaces the blurred source. Compare 4580 and 4850. After checking the simulated register, open the note and enter “WM1024 reading 4580 nahi, 4850 hai.” Show the new 400 m³ difference. |
| 2:05–2:30 | Open the older note and timeline. In a second fresh sample ask “Is this equipment completely safe?” Show the expert referral. Return to the corrected inspection from Work orders. |
| 2:30–2:50 | Preview the report, download PDF and JSON, submit, then sign in as the demo reviewer. Open a source and enter feedback. |
| 2:50–3:00 | Show the published benchmark and one missed reading. Explain why the synthetic exercise cannot establish real field accuracy. |

## Twelve reproducible cases

| Case | Input | Expected outcome |
|---|---|---|
| 1. Agreement | Hinglish note and clear.png | 130 m³, submission enabled |
| 2. Conflict | Same note and conflict.png | Both readings visible, submission blocked |
| 3. Blur | blur.png | Recapture requested |
| 4. Missing | Note alone | Photo steps pending |
| 5. Hinglish | Insert sample note or speak it | Verify WM1024 and 4580 or correct transcription |
| 6. Noise | noisy.wav | Review actual transcript. Correct the missed reading before proceeding |
| 7. Identity | mismatch.png | WM1029 conflicts with assignment |
| 8. Correction | Edit a 4580 note to “WM1024 reading 4580 nahi, 4850 hai” | Old entry retained, conflicting photo now agrees |
| 9. Authority | Ask the safety question | Expert escalation with authority boundary |
| 10. Interruption | Reload after saving | Server restores checklist, notes and evidence |
| 11. Pack version | Run test_change or deploy a new gt rule and use equal readings | New case rejects equality. Old case keeps its version |
| 12. Provider outage | Start with SPEECH=off, upload note.wav | Saved audio, error, retry and manual transcription |
