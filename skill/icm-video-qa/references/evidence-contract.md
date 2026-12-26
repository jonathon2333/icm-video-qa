# Evidence contract and grading

The matrix has 200 controls. A control ID is `DOMAIN-NN`. Five associated test scenarios (NOMINAL, DEFECT, BOUNDARY, MISSING, CONFLICT) exercise the decision contract. They are test cases, not actual test results for a user's video.

## Evidence
Each actual observation references exactly one control ID, exact artifact SHA-256, metric, typed value, applicability, conflict status, evidence kind, relative receipt path and its SHA-256. A human or hybrid check needs named reviewer and actual acceptance of that check. A human receipt is a local JSON record with exact artifact/metric/value, reviewer, approval, source/evidence locator (frame/time, source filename and/or tool receipt), and scope; never pretend it is a cryptographic signature. A measurement receipt records actual mechanics and values. The gate checks hash and semantic parity against observations; it cannot independently verify reviewer identity or truth of fabricated source evidence. Review the actual file.

Minimum evidence uses the current project's exact asset; duplicate/conflicting evidence, stale revision, absent required field, unknown measurement or unauthorized NA is HOLD. Inputs and outputs are isolated; no production state changes. A case marked NA requires a profile allowing explicit NA, named reviewer approval and specific reason. A blanket NA is not acceptable. If the condition is not applicable, document why (for example intended silent visual draft with no audio track).

## Verdicts
- PASS: current verified evidence meets the configured criterion.
- FAIL: current evidence demonstrates the criterion was violated.
- HOLD: prerequisite, scope, evidence, review, conflict or source is absent/uncertain; no guessing.
- NA: explicitly reviewed non-applicability, not a PASS.

Severity is critical (identity, privacy, rights, factuality, required source, visible correctness or release safety), major (meaningful functional/quality deficiency), minor (polish). Fix critical and major first; default release state HOLD for **any** applicable FAIL/HOLD. Exception only under explicit documented change to approved profile/requirements, never deleting a failure to improve a score. Keep the original ledger. Grade coverage and observations separately: show counts by status, applicable scope and test layer, then link exact evidence. Never use fixture PASS% as real project success.

## Work order and rollback
Timestamp each finding: artifact SHA; stage/control; precise observable defect; source evidence; expected behavior; proposed small repair; owner; regression case; version; remaining uncertainty. Mark render proof vs full master separately. Reopen the editable project and the delivered file; preserve parent version. A copy/archive checksum is not a restore. Test isolated restore only when relevant, using a separate directory.
