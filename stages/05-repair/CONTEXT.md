# Repair

**Inputs:** Exact failure ledger and previous accepted source/candidate digests.

**Output contract:** Bounded new revision, root cause, proposed change, short proof, exact before/after evidence and rollback parent.

**Guard:** Do not modify source or unrelated sections; stop on unavailable source or required authorization.

Read only the necessary matrix domain and supporting references. Save results in the run directory; never overwrite originals. Stop on missing input and record the exact next action. Pass the output reference and artifact hash to the next stage.
