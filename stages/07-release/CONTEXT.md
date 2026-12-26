# Release

**Inputs:** Current actual-artifact ledger, owner decision, confirmed intended destinations.

**Output contract:** Ready-for-human-approval or HOLD plus exact evidence; if separately approved, verified destination receipts and final rollback state.

**Guard:** Never turn a score or technique proof into release authorization; verify each destination independently.

Read only the necessary matrix domain and supporting references. Save results in the run directory; never overwrite originals. Stop on missing input and record the exact next action. Pass the output reference and artifact hash to the next stage.
