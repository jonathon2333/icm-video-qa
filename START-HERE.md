# START HERE — version 1.6.2 private candidate

**Purpose:** independently decide whether an exact video is ready for human review/release, identify defects with timestamps, and make fixes durable without loading unrelated project history.

1. Read `context/CONTEXT.md`, `skill/icm-video-qa/SKILL.md` and the mandatory [Connected Components preflight](docs/CONNECTIONS.md). Select the matching lane and verify basic tools before any QA. Recommended tools are conditional; do not auto-install.
2. Create a private, separate run directory. Pin approved creative brief, exact source and target artifact SHA-256, intended destination, copy ledger, script/cues, delivery profile, rights and owner. Do not add originals, reviewer data or customer information to this repository.
3. Follow `stages/01-intake/CONTEXT.md` through `07-release/CONTEXT.md` in order. Each stage has a single job and explicit handoff. Stop on HOLD rather than manufacture evidence.
4. Use the relevant controls from `matrix/controls.psv`; the matrix's 1,000 cases are regression scenarios, not a mandate to review 1,000 rows per render. The 200 applicable control verdicts are the release ledger.
5. Measure the actual final export, then inspect full-resolution frames and normal playback, including source-to-render correspondence, critical text, transitions and real audio. A successful encode or a fixture pass is not visual acceptance.
6. Keep previous accepted media immutable. Make a bounded proof, fix the first failure, replay known-good and known-bad cases, then QA the new complete output. Log changes in a project-local copy of `memory/feedback-template.md`.
7. Report PASS, FAIL, HOLD or reviewed NA distinctly, separate actual mechanical evidence from human judgement, and carry the exact approval gate. Verify each destination separately only if the owner authorized publication.

No model access or agent framework is required. This skill can be read by one human or one AI operator. The public repository contains synthetic fixtures, generic instructions and anonymized actual-media validation notes; no raw user media.

For optional local detector triage, choose only the relevant specialized [scene/pacing](skill/icm-scene-pacing-qa/SKILL.md), [board/caption](skill/icm-board-caption-qa/SKILL.md), or [narration](skill/icm-narration-qa/SKILL.md) skill. Retain their candidates inside the private Measure→Review→Repair→Regression flow.

If an approved delivery requires a quiet audio ending, use the optional hash-bound tail diagnostic in [narration QA](skill/icm-narration-qa/SKILL.md); interpret only technical levels and preserve the human speech-boundary HOLD.

Use [visual continuity](skill/icm-visual-continuity-qa/SKILL.md) for declared anchors/foreground/phone clearance and [correction regression](skill/icm-correction-regression-qa/SKILL.md) to preserve exact mapped evidence and protect guard spans. Actual recorded and animated lane evidence are distinct.

For a clean independent demonstration of the five specialized skills, follow [the two-lane evidence walk](examples/independent-demo-walk.md). The genuine-camera benchmark uses a verified silent CC0 clip and deliberate test defects, not owner footage. Synthetic animation remains a separate lane.

For opening hooks, thumbnails, initial proof and payoff, use [the 2027 hook QA playbook](docs/HOOKS-2027.md). Run the independent diagnostic for a standalone final video or exact Content Repurposing Tool output and supplied actual human review. Record timed evidence and retain HOLDs; this is not an automatic semantic or release verdict.
