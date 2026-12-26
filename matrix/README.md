# Matrix

`controls.psv` is the only editable source inventory: 200 unique metrics/controls, 10 per each of 20 domains. `matrix.csv` (1,000 rows + header) is spreadsheet-ready; `cases.jsonl` is the machine-readable fixture corpus with typed evidence. Regenerate both using `python scripts/qa_matrix.py build`. One control yields five distinct evidence scenarios: nominal PASS, defect FAIL, boundary/alternate corroborated PASS, missing HOLD, conflict/stale HOLD. An actual quality-control finding references a control ID, not all five case IDs. Fixture output does not grade a real video.

Profiles can override numeric thresholds per control ID. Validate against source/destination and the project brief; default numeric values are deliberately conservative starting criteria, NOT universal certification or current upload rules. A zero-count metric means no observed unexpected defects within applicable reviewed coverage; missing scope/evidence is HOLD, not zero.
