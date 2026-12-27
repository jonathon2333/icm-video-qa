---
name: icm-narration-qa
description: Diagnose genuine spoken-narration timing, missing and repeated phrase candidates with offline ASR and pause analysis.
---
# Narration QA
**Skill:** only owner-authorized spoken narration, not music. Pin reference script/captions and exact video. Use local faster-whisper 1.2.1 with an explicit offline model path and manifest of exact hashes. Never download a model implicitly, upload narration or clone a voice. Run `scripts/detectors.py ... asr --model ... --manifest ... --reference ...`; compare exact phrase counts and timecoded cues. Natural speech variants, acronyms and numeric spelling may differ from captions.
**Context:** identify approved natural pauses, intended reading hold, line-start/end timing and reference provenance. ASR candidates do not establish authenticity, factuality, caption completeness or lip-sync.
**Memory:** store exact timecoded candidate, reference and independent listening result privately; distinguish words changed by recognition from actual audio omissions. Keep sensitive transcript out of public repo.
**Durability:** compare before/after same model and approved reference, test known missing/duplicate/intentional repeat synthetic cases, verify final transitions and genuine pronunciation manually before release.

## Optional delivered audio ending
If the reviewer specifies a quiet ending, copy `examples/audio-tail-plan.json` to the private run directory and replace the SHA-256 placeholder with the actual final export's hash. Set the agreed duration and peak threshold, and timing tolerance. Run:
```sh
python scripts/audio_tail_review.py path/to/render.mp4 private-tail-plan.json new-receipt.json
```
The CLI creates a new receipt, never rewrites media or an existing receipt, and exits 2 for human review even when the measured tail meets the declared threshold. It decodes one audio stream at its source rate/channel count and measures the final requested samples across all channels. Missing/ambiguous streams or timestamps and inconsistent audio/video end or decoded duration are technical HOLD. RMS alone can hide a transient or one loud channel. Review the actual last spoken word and audio fade separately; the receipt always records `HOLD_SPEECH_BOUNDARY_UNVERIFIED`. Numerical digital silence is not proof that speech was preserved, and no silence requirement should be assumed for media without a declared quiet ending. Do not upload narration or raw artifacts.
