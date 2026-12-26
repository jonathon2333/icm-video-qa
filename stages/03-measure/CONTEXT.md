# Measure

**Inputs:** Pinned video and profile; exact timestamps, expected audio and frame plan.

**Output contract:** Actual probe receipt and observations; decode result, stream metadata, timestamp, dark-frame and static-hold triage with source hash.

**Guard:** No subjective quality or permissions claims from a probe; report unavailable measurements.

Read only the necessary matrix domain and supporting references. Save results in the run directory; never overwrite originals. Stop on missing input and record the exact next action. Pass the output reference and artifact hash to the next stage.
