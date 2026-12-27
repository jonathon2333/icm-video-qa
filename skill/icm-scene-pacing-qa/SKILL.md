---
name: icm-scene-pacing-qa
description: Review cuts, fades, freeze candidates and reading holds with local timecoded detectors.
---
# Scene and pacing QA
**Skill:** start in parent intake and pin exact render, intended cue/transition map, reading holds and motion spans. Run optional detector via `scripts/detectors.py`; scene threshold is a proposal, never definitive. Run freezes with a declared duration and compare against the approved pause/hold map. Pair with `pacing_triage.py` for narrated quiet spans. A moving transition or subtle rail can be flagged as a static scene; a planned static card can be valid.
**Context:** use approved cue list, artifact hash, tool versions, scene threshold, fps and intended motion plan. Retain detector receipts privately. Sample actual frames before/at/after candidate and at anticipated transitions not detected.
**Memory:** record each actual missed or false-positive cue, selected correction and unchanged guards in parent private feedback template.
**Durability:** replay identical thresholds against before/after exact hashes, compare corresponding cues, no automatic cuts. HOLD unobserved visual and release gates.

**Optional exact hold-plan review:** Supply a sorted, nonoverlapping timeline of intended static holds with reasons and the exact artifact SHA-256 (see examples/freeze-hold-plan.json). Run the freeze detector with `--hold-plan`; review complete declared holds, inspect each uncovered piece of an overrunning/unplanned freeze, and HOLD any trailing event with no measured end. Do not use the resulting classification as a verdict. Check both adjacent frames and expected motion; even a planned still may be an actual edit error. Invalid/stale plan or malformed event evidence is HOLD.
