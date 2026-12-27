---
name: icm-video-qa
description: Review rendered video, animations, explainer graphics, monitor and chalkboard composites, captions, voice-over, and social delivery against evidence-first QA controls; identify timestamped defects, run measured checks, plan bounded repairs and verify a revised export. Use for video QA and reusable QA/regression matrices, not ordinary unrelated editing or automatic publication.
---
# ICM Video QA

Resolve the exact delivered artifact and latest owner-approved brief before testing. Begin at [START-HERE](../../START-HERE.md). If the complete repository is not present, HOLD tests that depend on unavailable files; do not pretend the skill alone includes the matrix/runner.

## Mandatory connected-component guardrail

Before any QA run, open [Connected Components](../../docs/CONNECTIONS.md) and
declare the lane. **Basic tools are required, recommended tools are conditional.**
Never report a check ran simply because a dependency is documented.

- **Matrix-only:** Require Python 3.10+ and the exact complete matrix/runner.
  Run the Python version check and matrix selftest; only synthetic decision
  routing is in scope. FFmpeg or a media model is not required for this lane.
- **Actual video QA:** Require Python 3.10+, working FFmpeg and ffprobe, authorized
  access to the exact original and intended export, and a private output
  location. Record successful preflight versions, exact hashes and the actual
  media probe/decode receipt before proceeding to measured review. Use
  `python -c "import sys; assert sys.version_info >= (3, 10); print(sys.version)"`,
  `ffmpeg -version`, and `ffprobe -version`; a known version string or installed
  executable alone is not a successful decode. When checking only hook evidence
  the standalone diagnostic needs Python and ffprobe, but full video QA still
  requires FFmpeg. Do not imply full video QA from a narrow check.
- **Hard gate:** If a needed basic tool fails or authorized source evidence
  is missing, HOLD that affected lane, name the missing component, and continue
  only independent checks that can genuinely run. Do not downgrade to a
  fabricated PASS, substitute an unqualified tool, silently skip a required
  check, or request/perform publication. Human review and actual artifact
  evidence remain mandatory for release readiness.
- **Recommendations, not mandatory installs:** Recommend Pillow + NumPy when
  specific visual tracking/ROI/phone-envelope measurements justify them;
  Tesseract when actual text/caption verification benefits; faster-whisper
  with a qualified local model for word/clip timing only if it beats manual
  review on relevant samples; PySceneDetect only if the qualified FFmpeg
  scene-boundary approach is inadequate. Optional editor JSON receipts are
  useful when available, never required. OpenCV, VMAF and SyncNet remain
  research-only. An absent optional component does not block an unrelated
  run. A selected optional detector cannot report results unless it is
  present, qualified and actually run; otherwise use the documented manual
  or baseline fallback or HOLD the affected check.
- **Lean adoption rule:** Identify a demonstrated outcome gap first; compare
  on matched authorized known-good/bad clips against the simplest existing
  approach for quality, time, reliability, and maintenance/resource cost.
  Recommend adding a dependency only after a material benefit is supported;
  no auto-install, blanket requirement, paid service, or version promotion.
  Record the decision and fallback in the run feedback.

1. **Intake:** hash source and rendered export, pin approved copy/cue map, profile, rights and exact version. Keep originals private and immutable. Distinguish requested visual review from final narrated/postable master.
2. **Plan:** select applicable controls, especially all critical checks. Read only needed matrix domains and relevant references. Use configured thresholds for the actual target; defaults are examples. Do not load or score all 1,000 synthetic cases as if they were real footage checks.
3. **Measure:** run the bounded mechanical probe on the actual export. Decode every required stream, inspect frame timestamps, audio presence and deliverable parameters. For exact missing or conflicting evidence, HOLD. A probe cannot prove mouth sync, correct factual text, human acceptance, rights or physical tracking.
4. **Review:** compare actual full-resolution rendered frames and normal playback with source, approved wording and cue manifest. For each defect record frame/timestamp, evidence link/digest, expected vs actual, severity, and precise repair. For screen art read [visual tracking](references/visual-tracking.md); for voice, accessibility and destination read [audio and delivery](references/audio-access-delivery.md). Review phone-sized crops, stable read holds, each transition, foreground occlusion and actual camera motion.
5. **Repair:** address root cause, not symptom. Use a short test of the intended repair before full render where practicable; preserve unrelated segments. Fixed typography and per-surface geometry; no ghost text, hand paint, unmotivated zoom or false claim of observed corners hidden from view. Retest known failure and known good.
6. **Regression:** reopen exact edited project and render, recheck whole output and all applicable critical controls, run held-out tests. Keep fixture results, actual measured checks, human decisions and untested controls separate. Save durable feedback, source hashes, links and restore/rollback evidence.
7. **Release gate:** use [evidence contract](references/evidence-contract.md), not average percentages. Any applicable failure or unresolved HOLD blocks ready status by default. Reviewed NA needs reason and named reviewer. A ready ledger is not permission to publish; obtain required approval and verify each destination separately.

Record directly observable evidence; if an assertion isn't supported, mark HOLD rather than guess. No credentials, public posting, unauthorized spending, training of voices, external transfers, or sharing private material as part of a QA run. Preserve the user's workflow and creative decisions.

For changes to existing videos, read [real-media regression](references/real-media-regression.md). Run the quiet-span triage separately on both versions when pacing is disputed. Log paired cue anchors and distinguish quiet candidates and sampled visual observations from verified defects or full playback.

For video opening and hook QA, read [2027 hook playbook](../../docs/HOOKS-2027.md), then run the optional hash-bound `scripts/hook_review.py` diagnostic on the actual authorized source and final video. It accepts the Content Repurposing Tool hook-review evidence contract or a standalone private brief. Review the actual phone-sized opening, spoken/visible evidence and delivered payoff; human observations are mandatory, a late intentional quiet opening needs a reason. Preserve the six manual criteria, timing and feedback receipts in the run notes. No predictive score, automatic editing, core matrix PASS or permission to publish.
