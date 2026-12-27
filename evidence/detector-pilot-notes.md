# v1.2.0 optional detector pilot
Private real-video tests and deliberately synthetic fixtures are separate. Files, screenshots, speech, identities, hashes and private paths are not included here.

| Detector & case | Observed | Decision boundary |
| --- | --- | --- |
| FFmpeg 7.1.6 scene score, two real shorts, 0.3 threshold | 3 and 7 candidate boundaries respectively | A cuts list is not edit recall: many visible card changes/fades are not flagged. No annotated ground truth for all boundaries. Inspect missed expected cues. |
| FFmpeg 7.1.6 freezedetect, matching real before/after excerpts, noise .003 and 2s threshold | Candidate 7.667s → 4.792s, consistent with reduced stationary hold in the correction; a separate short had 13 completed freeze candidates | Planned reading holds and motion below threshold may be valid. Review actual frames and speech; don't delete automatically. |
| Tesseract 5.5.0, same expected headline at three real cue samples, 360px vs 1080px | Headline exact phrase detected at all 3/3 both widths. Word hypotheses totals 112 vs 127; lower-scale information loss is a diagnostic, not proof every word is readable. | Some extra OCR text/noise is expected and confidence is not accuracy. Native phone UI not tested. |
| Tesseract 5.5.0, real silent illustrated countdown, one approved headline expected at one of four cues | Detected at the intended 20s cue; absent at 12, 30 and 39s as expected. | No claim of comprehensive copy accuracy, frame stability or story authenticity. |
| faster-whisper 1.2.1, offline hash-pinned base.en model, real existing spoken narration | 11 segments; 136 normalized word hypotheses vs 135 tokens in final authored caption reference. 15/22 exact cue phrases located; remaining 7 flagged for listening. No extra exact phrase candidates. Matching cue start offset max 0.10s; end offset max 0.82s (caption dwell/ASR mismatch may explain; not a defect verdict). | No automated transcription accuracy, word omission, duplication or lip-sync claim; no model training or upload. |
| PySceneDetect 0.7.4 optional adapter | Package absent; pinned dependency fetch timed out. Adapter HOLD verified; no backend integration test. | Existing FFmpeg scene detector remains usable. Do not silently substitute detector thresholds. |
| Synthetic fixtures | Known 3s hard cut, static segments, known board text; parser tests for missing/extra and intentional repeats, timed cue and model hash refusal. | Fixtures validate selected mechanisms, not general detector accuracy. |

Tested tool versions are recorded in each output. The Tesseract and faster-whisper adapters fail closed for unqualified versions. The PySceneDetect adapter requires 0.7.4 of the headless package; no accuracy claim until dependencies and real annotated cases are verified. FFmpeg filters tested on version 7.1.6. Local upstream tools are not bundled. User footage and transcripts stay private.

## Roadmap and stage routing
1. Scene/freeze and dwell candidates: implemented; use the scene-pacing skill, ICM Measure then Review.
2. Board/caption OCR: implemented; use board-caption skill, sample before/during/after holds. OCR frame stability is supplemental; actual geometric registration and tracking remain future validation.
3. Narration timing/missing/duplicate cues: implemented as exact ASR cue diagnostics; use narration skill, independent listening required.
4. Visual continuity (planar tracking, occlusion, safe zones): future. Require ground-truth visible corners, test actual perspective and foreground occlusions at mapped times, native phone UI captures, before/after unchanged guards. Do not claim optical tracking based on OCR.
5. Timecoded correction/release report: existing core QA and v1.1 paired regression preserve before/after evidence; automated integration into one human-approved correction report is future. No auto-editor, automatic cutting or publishing.

Upstream license links: [FFmpeg licensing](https://ffmpeg.org/legal.html) (build-dependent LGPL/GPL; no binaries distributed), [Tesseract](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE) Apache-2.0, [PySceneDetect](https://github.com/Breakthrough/PySceneDetect/blob/main/LICENSE) BSD-3-Clause, [faster-whisper](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE) MIT. Separate models/weights and dependencies retain their own licenses; no weights distributed.

Regression receipt: 1,000/1,000 existing synthetic decisions matched; existing 30 tests passed, five pacing tests passed, 11 new detector tests passed (including two generated media fixtures). Real-media detector output remained diagnostic.
