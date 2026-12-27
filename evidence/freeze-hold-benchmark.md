# v1.5.0 private candidate: declared-hold / freeze triage
Date 2026-12-27 Pacific. Baseline public v1.4.0, exact main commit 862b13786f983cb69829ab6df6892608992641eb. Public baseline not modified by this candidate.

## Why
Baseline FFmpeg detector returned three start timestamps and two end timestamps for each seeded clip. It did not pair the result, distinguish a complete intended hold from a partial overrun or explicitly classify an open tail. The reviewer had to do all that manually. This upgrade keeps the same physical detector/noise/duration threshold; it adds ordered validation, source binding, a declared hold map and actionable timestamped review categories. It does NOT claim improved raw detector recall or that an intended hold is visually acceptable.

## Reproduce
Use Python 3.10+ and FFmpeg 7.1.6 (tested). No account/model or new optional dependency.
With a new directory outside the repo:
```sh
python scripts/demo_freeze_holds.py --output-dir /private/new-run
# Optional previously qualified silent CC0 reference:
python scripts/demo_freeze_holds.py --output-dir /private/new-camera-run --camera /private/Approaching_the_Garip_Islands_by_boat.webm
```
The exact camera provenance, license, 14,562,410-byte source and SHA-256 are in [v1.4 notes](seeded-live-action-demo-notes.md). This run independently reopened that exact SHA and ffprobe confirmed a video-only AV1 stream. The benchmark does not download anything. Synthetic animation is independently generated RGB patterns. The camera derivative uses 120 decoded frames, 10 fps, 320x180; synthetic 160 frames, 10 fps, 160x90. Both use lossless FFV1 MATROSKA to preserve repeated frames. No media is packaged. Thresholds fixed to noise .003 and duration 1s before tests.

| Lane | Declared / observed complete | Partial overrun | Open-ended | Clean control |
|---|---|---|---|---|
| Animation | 2–5 s | 7–11 s, uncovered 9–11 s | 13 s, no measured end | 0 candidates |
| Genuine silent camera with deliberate seeded change | 1–3 s | 4–7 s, uncovered 5.5–7 s | 9 s, no measured end | 0 candidates |

All four encoded fixture expectations matched. The starts and ends match baseline; only interpretation, validation and actionable timestamps changed. Actual output [JSON](freeze-hold-benchmark-results.json). The seeded ground-truth tail boundaries are known from generation; the detector still cannot report the end and we intentionally do not invent it. Status remains REVIEW_REQUIRED even when a declared hold covers the entire measured interval or no candidates are found. Plan hash and exact media SHA required; changed media, malformed event order, invalid/nonfinite times and overlapping or outdated plans fail closed. Timeline is the FFmpeg detector's decoded playback time; for offset/VFR/edit-list sources separately inspect the mapping; not qualified here. A declared hold is an input assertion, not an independent approval. Inspect normal playback and compare actual source, intended motion, audio, readability and creative judgment. This controlled test does not estimate general population precision/recall, natural defects, genuine owner recordings, subtitles or lip sync. Test-specific results are not a release certification.
