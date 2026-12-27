---
name: icm-scene-pacing-qa
description: Review cuts, fades, freeze candidates and reading holds with local timecoded detectors.
---
# Scene and pacing QA
**Skill:** start in parent intake and pin exact render, intended cue/transition map, reading holds and motion spans. Run optional detector via `scripts/detectors.py`; scene threshold is a proposal, never definitive. Run freezes with a declared duration and compare against the approved pause/hold map. Pair with `pacing_triage.py` for narrated quiet spans. A moving transition or subtle rail can be flagged as a static scene; a planned static card can be valid.
**Context:** use approved cue list, artifact hash, tool versions, scene threshold, fps and intended motion plan. Retain detector receipts privately. Sample actual frames before/at/after candidate and at anticipated transitions not detected.
**Memory:** record each actual missed or false-positive cue, selected correction and unchanged guards in parent private feedback template.
**Durability:** replay identical thresholds against before/after exact hashes, compare corresponding cues, no automatic cuts. HOLD unobserved visual and release gates.
