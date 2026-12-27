---
name: icm-board-caption-qa
description: Diagnose board and caption readability with local OCR, stable text checks and phone-sized samples.
---
# Board and caption QA
**Skill:** intake approved copy and timestamps, board region and intended phone presentation. Run Tesseract 5.5.0 via `scripts/detectors.py ... ocr` at a defined phone width and source-width samples. TSV word boxes and confidence are diagnostics. For temporal stability, inspect several mapped frames within each settled hold; compare exact words and spatial crop in actual imagery. OCR variation alone is not evidence of moving text.
**Context:** expected wording, timecoded regions, language and viewport, manual readability and occlusion, native overlay. If phone-width OCR omits words but a human reads them, mark OCR miss not video failure. If a source-wide frame also misses text, inspect image and font before repairing.
**Memory:** keep actual source and phone frame observations, false positives/negatives and corrective typography in private feedback.
**Durability:** rerun exact same frames/width against candidate and protect unrelated regions; compare actual visual tracking and native UI separately; HOLD if not observed.
