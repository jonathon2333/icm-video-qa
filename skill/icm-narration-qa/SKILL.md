---
name: icm-narration-qa
description: Diagnose genuine spoken-narration timing, missing and repeated phrase candidates with offline ASR and pause analysis.
---
# Narration QA
**Skill:** only owner-authorized spoken narration, not music. Pin reference script/captions and exact video. Use local faster-whisper 1.2.1 with an explicit offline model path and manifest of exact hashes. Never download a model implicitly, upload narration or clone a voice. Run `scripts/detectors.py ... asr --model ... --manifest ... --reference ...`; compare exact phrase counts and timecoded cues. Natural speech variants, acronyms and numeric spelling may differ from captions.
**Context:** identify approved natural pauses, intended reading hold, line-start/end timing and reference provenance. ASR candidates do not establish authenticity, factuality, caption completeness or lip-sync.
**Memory:** store exact timecoded candidate, reference and independent listening result privately; distinguish words changed by recognition from actual audio omissions. Keep sensitive transcript out of public repo.
**Durability:** compare before/after same model and approved reference, test known missing/duplicate/intentional repeat synthetic cases, verify final transitions and genuine pronunciation manually before release.
