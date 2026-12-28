# ICM Video QA — 1,000-case quality matrix

**Mandatory preflight:** [Required and recommended connected components](docs/CONNECTIONS.md). Python is required for the matrix; full actual-video QA also requires working FFmpeg/ffprobe and authorized exact media. Optional tools are recommended only for an evidenced quality/time/reliability gap.

A reusable, local-first quality-assurance skill for authored and AI-assisted video, motion graphics, animated presenters, screen replacements, captions, training videos, reels, and deliverables. The goal is **evidence before acceptance**, not a high score that hides a critical defect.

## What's included

- **200 distinct controls in 20 QA domains, 1,000 evidence scenarios**: nominal, observed defect, exact boundary/alternate corroborated pass, missing evidence, conflicting/stale evidence.
- The actual [matrix spreadsheet](matrix/matrix.csv), [machine-readable cases](matrix/cases.jsonl), and [source control definitions](matrix/controls.psv).
- One portable skill ([SKILL.md](skill/icm-video-qa/SKILL.md)) and a seven-stage ICM-style routing workflow ([START HERE](START-HERE.md)).
- A standard-library Python decision engine and a local FFmpeg/ffprobe mechanical media checker. No AI API, account, cloud upload, credentials or model required.
- Physical board tracking, temporal identity, correct typography, readable holds, visual composition, audio health and sync, accessibility, claims, license/privacy, publication verification, version recovery, and regression tests. Each control includes a metric, criterion, evidence method, defect example and concrete repair.
- Actual checked-in [synthetic decision-run results](evidence/synthetic-decision-results.json) and [integration test log](evidence/integration-test-results.txt).

**Evidence boundary:** the 1,000 rows are independently executable synthetic decision/routing scenarios, derived from 200 substantive controls. They are not 1,000 real defects detected in live videos. Fixture tests exercise the evidence gate and selected mechanical measurements on tiny generated test videos. Human, factual, rights, occlusion, physical tracking, perceived quality and release checks still need actual evidence and review. No live publishing, automatic external actions, OCR/ASR accuracy claims, production certification or accessibility certification.

Actual-media pilot: see [real-video testing notes](evidence/real-media-validation-notes.md) and [paired regression workflow](skill/icm-video-qa/references/real-media-regression.md). Testing five real files does not extend the synthetic-case count. See the [upstream tool evaluation](skill/icm-video-qa/references/tool-evaluation.md) for prioritized future detector experiments.

## Optional local detectors

**v1.5.0:** freeze triage can now compare measured intervals to a hash-bound declared reading-hold plan. See [controlled benchmark and limitations](evidence/freeze-hold-benchmark.md). This is not an automatic pass or edit decision.

See [actual detector pilot results](evidence/detector-pilot-notes.md). Stage-specific skills: [scene and pacing](skill/icm-scene-pacing-qa/SKILL.md), [boards and captions](skill/icm-board-caption-qa/SKILL.md), [spoken narration](skill/icm-narration-qa/SKILL.md).

For authorized local files only (outputs stay private):

```sh
python scripts/detectors.py video.mp4 --out scene.json scene --threshold .3
python scripts/detectors.py video.mp4 --out freezes.json freeze --duration 2
# Replace the template hash and intervals with independently declared values:
python scripts/detectors.py video.mp4 --out hold-review.json freeze --duration 2 --hold-plan examples/freeze-hold-plan.json
python scripts/detectors.py video.mp4 --out board.json ocr --times 5 5.5 6 --width 360 --expected "Example heading"
python scripts/detectors.py video.mp4 --out spoken.json asr --model /local/model --manifest model.json --reference cues.json
python tests/test_detectors.py
```

Model manifest requires an explicit revision and SHA-256 mapping for model.bin, tokenizer.json, config.json and all other required offline assets. Reference is a JSON list of strings or objects with text, start_s and end_s. PySceneDetect 0.7.4 adapter is held pending dependency qualification; FFmpeg is a tested separate fallback. OCR and ASR are candidate evidence, not quality verdicts.

## Visual continuity and timestamped correction reports

See [v1.3 private-media pilot summary](evidence/visual-regression-pilot-notes.md), [visual continuity skill](skill/icm-visual-continuity-qa/SKILL.md), and [correction/regression skill](skill/icm-correction-regression-qa/SKILL.md). Plan a private exact-frame or ROI check, then run:

```sh
python scripts/visual_continuity.py private-visual-plan.json --out private-visual-result.json
python scripts/regression_report.py before.mp4 after.mp4 private-correction-plan.json --out private-report.json
python tests/test_visual_regression.py
```

See [fictional input shapes](examples/visual-regression-plans.md). Only manually observed quads are eligible for planar diagnostics; OpenCV feature/occlusion detection is unqualified. Report evidence files must be relative to the plan directory, SHA-bound, and separately reviewed. Missing/retimed guard evidence is explicit HOLD, never a blanket acceptance.

## Reproducible two-lane portfolio demo

[Independent evidence walk](examples/independent-demo-walk.md) — generate a fictional animated board and a licensed real-camera benchmark with deliberately blurred, darkened, cropped and frozen intervals, compare against exact reference, and inspect documented cross-flags. [Results and source provenance](evidence/seeded-live-action-demo-notes.md). This demonstrates QA on controlled alterations, not recovery of missing source detail or autonomous editing. No video binaries are included.

## Quick start

Install Python 3.10+ and FFmpeg/ffprobe for actual media measurements. The matrix decision self-test itself needs only Python.

```sh
python scripts/qa_matrix.py build
python scripts/qa_matrix.py selftest
python tests/test_qa.py
python tests/test_pacing_triage.py
```

**Public generic v1.6.0 — audio ending QA:** a separate hash-bound final audio-tail diagnostic measures full decoded PCM samples across every channel, distinguishes an over-threshold ending from a declared quiet tail, and holds on missing/ambiguous streams or end-timing inconsistencies. The threshold and duration are reviewer inputs, not universal publication standards. See [benchmark and limitations](evidence/audio-tail-benchmark.md), [example plan](examples/audio-tail-plan.json), and [narration skill](skill/icm-narration-qa/SKILL.md). This is a technical review, not speech recognition, editorial release, or an edit command.

For a real video, make an **approved delivery profile** from [examples/delivery-profile.json](examples/delivery-profile.json), edit the exact dimensions, rational frame rate, duration, expected frame count, audio and black/hold spans. Width and height mean display-oriented pixel dimensions, not the stored raster when an exact right-angle display matrix rotates it. The probe reports both coded and oriented dimensions. Unsupported or ambiguous transforms HOLD the three geometry checks; actual upright content, captions, mirroring, and platform playback still require viewing. Remove settings that are not known instead of guessing. Keep sensitive source files outside this repository.

```sh
python scripts/probe_media.py path/to/review.mp4 my-profile.json my-new-review-dir
python scripts/qa_matrix.py review path/to/review.mp4 my-new-review-dir/observations.json --profile my-profile.json --out my-new-review-dir/review.json
```

The second command normally returns exit **2 = HOLD** because most controls require a human or hybrid reviewer. This is expected and deliberate. The probe reports measurements, not publishing authority. Run only the applicable stages of the skill; record reviewed non-applicability with a reason, reviewer and evidence. A release ledger requires exact current-artifact receipts; no average score can hide a critical fail. Exit 0 means **ready for human approval**, never authorized to publish.

## ICM organization

This project is an original implementation inspired by Jake Van Clief's [Interpretable Context Methodology](https://github.com/RinDig/Interpretable-Context-Methodology): small stage files give the next operator exactly the context and input/output contracts it needs. Reopen START-HERE, the current artifact manifest, the relevant subset of the matrix and the newest feedback; do not load all 1,000 rows for one localized check.

The seven stages separate intake, planning, measurements, human review, bounded repair, regression and release. The [evidence schema](skill/icm-video-qa/references/evidence-contract.md) specifies what to record and when to HOLD. [Physical tracking and visual QA](skill/icm-video-qa/references/visual-tracking.md) covers the screen replacement failure mode; [audio, accessibility and delivery](skill/icm-video-qa/references/audio-access-delivery.md) covers domain-specific measurement and device review.

## Reuse and contribution

The project is MIT-licensed. Use the thresholds as a **starting profile**, not universal laws or platform certification. Pin the actual destination requirements, source files and exact revision. Changes to a check should include a known failure, known good case and a held-out case, with before/after evidence and a safe rollback. Do not submit private footage, confidential output, credentials or customer data as bug reports or fixtures.


## Opening hook and retention QA (v1.6.1 private candidate)

The [2027 hook playbook](docs/HOOKS-2027.md) documents current official platform
guidance, forecast boundaries and seven creative approaches. The optional
`scripts/hook_review.py` supports standalone video or the separate Content
Repurposing Tool hook-candidates and reviewer receipt contract. It independently
reopens exact authorized source and export, checks measured duration, approved
hook variant, timed subject/promise/proof/payoff observations, the six manual
criteria and optional producer receipt. It does not choose footage, insert
overlays, recognize claims, validate performance, clear the 200-control ledger
or grant publication permission. Missing evidence remains HOLD.

Use [the example brief](examples/hook-brief-template.json),
[review template](examples/hook-review-template.json), and
[feedback worksheet](examples/hook-experiment-template.json). See
[validation notes](evidence/hook-review-notes.md) for actual tests and remaining
integration limits. All existing approved v1.6.0 controls remain unchanged.
