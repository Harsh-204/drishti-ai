# Drishti AI benchmark
Synthetic display cards and notes. Two synthetic English recordings share one script. Local CPU. Ratios range from zero to one.

| Measure | Development | Holdout |
|---|---:|---:|
| n | 6 | 5 |
| images | 5 | 4 |
| missing_correct | 1 | 1 |
| number_correct | 1 | 1 |
| id_correct | 1 | 1 |
| ocr_exact | 0.8 | 1 |
| baseline_ocr | 0.8 | 1 |
| ready | 0.3333 | 0.4 |
| outcome_accuracy | 1 | 1 |
| baseline_outcome | 0.5 | 0.4 |
| incorrect_completion | 0 | 0 |
| precision | 1.0 | 1.0 |
| recall | 1.0 | 1.0 |
| f1 | 1.0 | 1.0 |

## Speech

- note.wav · 8521.6 ms · WER 0.8571428571428571 · CER 0.5352112676056338 · Meet our number WM1024, current reading for 580. · {'meter_id': 'WM1024'}
- noisy.wav · 1896.0 ms · WER 0.8571428571428571 · CER 0.5352112676056338 · Meet our number WM1024, current reading for 580. · {'meter_id': 'WM1024'}

Median 1336.4 ms and P95 5233.35 ms across 11 media calls. One cold speech load. Local API fees $0. Hosting cost and human escalation rates unavailable.

{'Tesseract': '5.5.0', 'Whisper': 'tiny', 'faster-whisper': '1.2.1', 'OpenCV': '5.1.0.95'}

## Failure review

- Case 4 · blur · ready False · exact OCR False

A missed spoken reading requires human correction. Holdout IDs differ but share a synthetic template. No field accuracy claim. See EVALUATION.md for protocol.
