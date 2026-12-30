# Evaluation protocol

Run `cd backend && uv run python evaluate.py` with the model cached or network access available. The script forces local speech and temporary disk storage. It does not submit data to a paid endpoint. Read the [generated report](evaluation/benchmark_report.md), [per-case CSV](evaluation/results.csv) and [full results](evaluation/results.json).

## Data and scope

Ground truth v1 has six development cases and five held-out cases. The held-out set uses fresh identifiers, readings, a Hindi digit sequence and different comparison outcomes. Labels were specified before the first evaluation. The same synthetic card design appears in both splits. These observations are neither independent field samples nor a blinded organizer test. No parameter was fitted on the held-out cases.

Run `cd backend && uv run python ../scripts/samples.py` to generate the development displays and work order. The evaluation regenerates holdout cards from their labels using DejaVu Sans Mono. Blurring uses a Gaussian filter of radius 13. No sample ID or filename enters the extractor or validation logic as a decision feature. The website illustration is excluded from benchmarks.

The two included synthetic English WAVs share the same script. One has seeded additive noise. Both use FFmpeg's Flite slt voice. To regenerate in a clean folder with a Flite-enabled build, run

```sh
ffmpeg -f lavfi -i "flite=text='Meter number W M one zero two four. Current reading four five eight zero.':voice=slt" -ar 16000 note.wav
ffmpeg -i note.wav -f lavfi -i 'anoisesrc=amplitude=0.012:seed=42' -filter_complex 'amix=duration=first' noisy.wav
```

## What was measured

The raw baseline runs Tesseract on the original card and uses a minimal digit-present rule on the unnormalized note and OCR text. It does not check IDs, agreement or chronology. It is deliberately simple. The full system uses the same inputs with structured extraction, quality checks and deterministic workflow rules. A positive outcome means ready for expert review. It does not mean the expert approved the documentation. The test suite covers actual returns and approvals separately.

- Both the reference and predicted ID and reading must match for exact OCR. The blurred image counts as a miss even though rejecting it was correct. The full system and raw OCR had the same exact match counts.
- Numeric and identifier accuracy cover typed notes. Missing correctness measures agreement on whether at least one required item is missing. The holdout included one positive contradiction, one missing photo and one reading below the previous value. Perfect precision and recall on one positive are weak evidence.
- The system got 6 of 6 development decisions and 5 of 5 held-out decisions right. The baseline got 3 of 6 and 2 of 5. Four cases were eligible for submission. The other seven were appropriately blocked. The incorrect readiness rate was zero on these examples.
- Speech is measured separately. WER and CER compare raw lowercased transcription with punctuation stripped from the prompt. Spelled digits and digit strings count differently. Both recordings yielded the correct ID but failed to extract 4580. In both cases the transcript contained “for 580”. The application asks the worker to confirm or edit. There is no independent spoken Hinglish score or measured improvement to the recognizer.
- Timings include media decoding, local storage and extraction for nine image calls and two ASR calls. The first speech call loads the model and the second reuses it. The median and P95 mix these workloads. They do not include browser or network round trips. This run used a shared Cloud CPU with a two-core quota, no visible GPU, and cached multilingual Whisper tiny weights.
- Local inference has zero API fees per eligible task. Hardware, storage, energy, human review time and cloud fees remain unmeasured. The harness cannot estimate human escalation frequency. The analytics screen separately measures actual operational escalations.

## Next study

Collect consented field recordings with independent transcription, multiple Hindi dialects, code switching, accents and measured noise levels. Split by worker and site. Include real meters with glare and occlusion, adversarially ambiguous documents, expert adjudication, additional contradiction types and a stronger baseline. Compare end-to-end numeric errors, manual corrections, elapsed field time and review workload before making a deployment claim.

The final standard run recorded a median of 1,336.4 ms and P95 of 5,233.35 ms for the mixed media calls. Speech took 8,521.6 ms cold and 1,896.0 ms warm. An earlier run during concurrent Docker and browser work measured 3,752.7 ms median and 12,885.5 ms P95. A separate run forcing OMP_THREAD_LIMIT=1 was stopped during transcription. Use the documented default threading for evaluation.
