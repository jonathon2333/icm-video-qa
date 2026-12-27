# Connected components — ICM Video QA v1.6.2 private candidate

This is a local-first evidence evaluator, not an editor or a video-generation/publishing integration. Start with START-HERE.md and the suitable stage skill. The mechanical probe, detector diagnostics, synthetic matrices and human release checks are distinct.

## Required vs recommended preflight

| Lane | Required before executing | If unavailable |
| --- | --- | --- |
| Synthetic matrix only | Python 3.10+, complete exact matrix/runner | HOLD execution; do not claim a synthetic test result |
| Full actual-video QA | Python 3.10+, runnable FFmpeg and ffprobe, exact authorized source/export, private run folder and actual-media probe | HOLD affected measurements and full readiness; independently review other supported evidence only |
| Opening-hook diagnostic only | Python 3.10+, runnable ffprobe, exact authorized source/export and human review | HOLD hook evidence; this narrower diagnostic cannot establish full readiness |

Run on the actual QA computer, not merely a prior install receipt:

```sh
python -c "import sys; assert sys.version_info >= (3, 10); print(sys.version)"
ffmpeg -version
ffprobe -version
```

For a matrix-only lane, just the Python check and matrix selftest are required.
For full-video QA, successful version calls are the first gate; next run the
existing probe, verify actual file access/hashes/decode and preserve the
receipt. For all release decisions, human content, rights and approval evidence
must still be present. Missing basic components mean HOLD for their lane.

### Recommended only when the outcome justifies it

- Visual continuity/ROI/phone-envelope checks: Pillow + NumPy, only qualified
  versions and actual anchor/measurement evidence.
- Board/caption text checks: Tesseract, with a human review of visible pixels.
- Accurate spoken cut timing: faster-whisper and hash-pinned offline model,
  only after a representative comparison demonstrates benefit vs manual cue
  review; no model download or auto-install.
- Scene cuts: existing FFmpeg first; PySceneDetect is a candidate only after
  a gap and comparative benefit are established and the adapter qualified.
- Matching editor receipts: optional; stand-alone human review works without them.
- OpenCV, VMAF and SyncNet: research-only, not baseline requirements.

Record the known gap, baseline, outcome comparison, setup cost and chosen
fallback. If an optional tool is missing, the unrelated checks continue.
If the selected check requires that tool, either use the documented qualified
fallback or mark the check HOLD. Never inflate complexity to increase counts.

| Component | Required for | Setup and safe verification | Missing / fallback |
| --- | --- | --- | --- |
| Python 3.10+ and authorized private local workspace | Core 1,000-case decision matrix | python scripts/qa_matrix.py build; python scripts/qa_matrix.py selftest; python tests/test_qa.py. This stdlib decision lane needs no model or subscription. | HOLD local execution; manual review, no claimed script result. |
| FFmpeg/ffprobe (tested 7.1.6) | Actual local media measurements/scene and freeze tests | Verify installed version and codec support, obtain authorized exact local source and separate output folder; run documented probe, pacing and scene/freeze commands. Review expected vs actual frames, audio and timestamps. Optional freeze hold plan uses only standard-library JSON, exact source hash and a separately declared cue map; no new dependency. Missing plan: ordinary candidate list and manual comparison; stale/malformed plan: HOLD. | HOLD missing measurements; do not silently substitute thresholds or tools. |
| Pillow 13.0.0 and NumPy 2.3.5 (qualified versions) | Optional visual continuity/regression and seeded benchmark | Install explicitly in approved isolated environment; follow README and examples/independent-demo-walk.md. Verify known transforms, control frames and exact matches. Optional --review also needs documented local font. | Manual frame review/HOLD; no optical tracking claim. No upstream binaries bundled. |
| Tesseract OCR 5.5.0 | Optional local board/caption diagnostic | Qualify pinned version, run OCR at known cue with approved crop/headline and inspect visible native pixels. | Manual text review; OCR hypotheses alone do not prove accuracy or readability. |
| faster-whisper 1.2.1 + exact offline hash-pinned base.en model/assets | Optional genuine speech/timing diagnostics | Explicitly supply locally qualified model and complete revision/hash manifest; compare timing to genuine authorized spoken reference and independent listening. Never use protected music or unknown speech as transcription material. | HOLD missing model or genuine narration; manual listening, no speech or lip-sync accuracy claim. |
| PySceneDetect 0.7.4 headless | Optional held adapter | Requires separately qualified dependency fetch and real annotated tests. Current dependency not available in pilot. | HOLD this adapter; qualified FFmpeg separate scene candidate route remains. |
| OpenCV feature/occlusion, VMAF, SyncNet | Research only | Separate qualified license/weights/build and annotated equivalence/tests before use. Not implemented evidence acceptance paths. | Human manual anchors/frames/audio and existing detectors; no independent tracking/sync certification. |
| Authorized media, exact source/cue/rights and human reviewer | Actual evaluation and approval | Use owner-supplied files in private approved local scope; compare source/revised hashes and intended cue. Camera benchmark source is explicit, hash-verified CC0 silent footage; animation lane is synthetic. Human independently checks semantic, full playback and release. | HOLD unavailable/unauthorized original or review; no reconstructed missing source or pretend validation. |
| Supported storage/file connector and editor or destination platform | Optional external retrieval, repair handoff and release checks only | Verify exact attachment/file access, native account/route and separate owner action approval. No storage, editor, social connector or scheduled publisher runs from this repo. | Refuse inaccessible/unauthorized media; use local fixture/QA plan, do not upload or post. |

No model API, OpenAI account, agents framework, cloud upload or video-generation service is required for the core; local codec/model optional tools are external, not bundled. Verify versions and applicable licenses before installing, and don't assume distribution or model rights from this repo's MIT license. Never place private footage, transcripts, source credentials, raw reviewer evidence or client data in the public repo. Keep each release human-approved. See evidence/detector-pilot-notes.md, evidence/visual-regression-pilot-notes.md, evidence/seeded-live-action-demo-notes.md and the independent walk for exact observed limits. Baseline thresholds are unchanged; the candidate adds optional hold-plan classification and stricter freeze-event validation.

**Opening hook QA:** the optional hook diagnostic requires only Python 3.10+ and ffprobe, authorized source/export and an actual human-reviewed hook plan. Optional Content Repurposing Tool v0.1.1-compatible JSON receipts are inputs only; that repository is not required to use the standalone path. No automatic transcript analysis, editing, posting or analytics connection.
