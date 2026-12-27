# Optional tooling evaluation — 2026-12-26 research snapshot

**v1.2 follow-up:** see [actual detector pilot results](../../../evidence/detector-pilot-notes.md). Local FFmpeg scene/freezes, Tesseract OCR and offline ASR now have tested adapters; PySceneDetect remains dependency HOLD. This earlier table records proposed validation, not current completed status.

The core remains an interpretable evidence contract and a local, FFmpeg-first workflow. These are upstream research candidates, not bundled dependencies, integrations or measured accuracy claims.

| Priority | Upstream project | Proposed QA improvement | Required acceptance test / limit |
| --- | --- | --- | --- |
| 1 | [FFmpeg](https://ffmpeg.org/ffmpeg-filters.html) | Existing decode, black, silence and pacing checks; evaluate freeze and EBU loudness diagnostics | Include intentional static slides, actual freezes, deliberate pauses and multiple delivery profiles; do not auto-fail candidates. |
| 2 | [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | Adaptive cuts, fades, scene lists and sampled stills | Compare against annotation of real edits; distinguish camera movement and holds from scene boundaries. |
| 3 | [Tesseract](https://github.com/tesseract-ocr/tesseract) | Board/caption OCR in fixed regions at several frames per cue | Compare against approved text; verify crop and perspective; changing OCR may reflect motion or recognition error rather than unstable copy. |
| 4 | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Word timestamps and speech-activity checks against the approved script | Measure omission, duplication, timing and transcription errors against human-reviewed speech. Voice activity is not a defect score. |
| 5 | [Netflix VMAF](https://github.com/Netflix/vmaf) | Reference-based perceptual encoding comparison | Only compare temporal/spatially aligned equivalent content. Never score a differently edited version against an unaligned prior timeline. |
| Research only | [SyncNet](https://github.com/joonson/syncnet_python) | Candidate audio-visual sync offset analysis | Verify license/model weights and evaluate separate real-face, stylized-avatar and profile cases. No blanket lip-sync accuracy claim; retain human review where tracking is unreliable. |

Next experiment: test each optional detector against a small licensed or owner-provided labeled corpus, log false positives and negatives, pin versions and document licensing before integration. Keep private media and evidence local. Do not copy upstream code or model weights into this MIT project without checking their applicable terms.
