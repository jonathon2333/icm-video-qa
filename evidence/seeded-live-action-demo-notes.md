# v1.4 two-lane reproducible benchmark
Separate genuine camera input from generated test scenes and actual owner-production review. In this public benchmark, the defects are **deliberately seeded transformations**, not naturally occurring camera defects. The restored output is the matching clean reference, not an AI reconstruction or automatic restoration claim.

## Qualified openly licensed camera source
Tom Hannen, *Approaching the Garip Islands by boat.webm*, 4 Aug 2023. [Uploader's primary file record](https://commons.wikimedia.org/wiki/File:Approaching_the_Garip_Islands_by_boat.webm) identifies own work and no audio and explicitly dedicates it under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Exact source bytes](https://upload.wikimedia.org/wikipedia/commons/1/1e/Approaching_the_Garip_Islands_by_boat.webm): 14,562,410 bytes, provider-published SHA-1 ee985a5e687e9a6aa796072974c5860f66d95268, locally verified SHA-256 10e8a00c1599ab3a97af282da67e2ba7a7cbd0740914e3d8ba5b7c407f3a573b. The local ffprobe inventory confirms one AV1 video stream, 1920×1080, 25fps, 12.36 seconds, *no audio*. Whole source and both demos decoded without error. The parent mechanical probe independently confirmed 309 decoded camera-source frames, exact duration and dimensions, zero nonmonotonic timestamps, cadence gaps or unexpected black frames; source ledger 10 PASS / 190 HOLD, not final approval. No protected soundtrack, user recordings, credentials or raw videos in the repo.

A six-second, 640×360, 12fps reference was normalized from the genuine recorded camera source. Separately, a six-second synthetic animation board was generated locally; its fictional text and geometry change position deliberately with the moving surface. No dependency, model or provider service is used to create these alterations beyond already-qualified Pillow, NumPy, FFmpeg. Both lossless test fixtures are 72 frames. For each lane:
- frames 0–11 and 66–71 remain untouched controls (18 frames);
- frames 12–23 (1–2s) apply Gaussian blur radius 4;
- frames 24–35 (2–3s) apply brightness multiplier 0.35;
- frames 36–47 (3–4s) crop centered 480×270 then scale to 640×360;
- frames 48–65 (4–5.5s) hold frame 48.
- the restored fixture regenerates the exact clean reference, not an inferred repair of unknown original content.

Fixed candidate thresholds before evaluation: blur Laplacian variance ratio <0.30 to matching source; dark mean-luma ratio <0.65; source-reference difference MAE >12/255 tagged as a potential crop-like change (not a crop classifier); freeze if successive candidate frames are identical and corresponding source frames are not. Actual results after decoding the lossless test fixtures:

| Candidate | Real camera hits / seeded frames | Synthetic animation hits / seeded frames | Other-seed cross-flags (camera / animation) | Unchanged-control hits |
| --- | ---: | ---: | ---: | ---: |
| Blur | 12/12 | 12/12 | 12/12 | 0/18 each |
| Dark | 12/12 | 12/12 | 0/0 | 0/18 each |
| Reference-difference crop-like | 12/12 | 12/12 | 19/12 | 0/18 each |
| Freeze | 17/18 | 17/18 | 0/0 | 0/18 each |

The first freeze-frame onset is unchanged, so no repeat is yet available; one-frame delay is expected with the pairwise method. Independent FFmpeg 7.1.6 freezedetect, threshold 0.7 seconds, noise .003, returned exactly 4.0–5.5 seconds in both seeded lanes and no candidates in the two baselines. Zero unchanged-control candidates is limited to these examples, not a validated population false-positive rate. Cross-flags show blur measurement is confounded by darkness and reference difference responds to multiple alterations. These are documented failure modes, not silently dropped observations. Both restored variants matched 72/72 decoded reference frames exactly. Whole review clips decoded successfully; sampled blur before/after visually inspected. A rendered comparison MP4 is available locally by adding --review; no raw or derived media are in the repository.

## Limits and next gates
This fills the public-source live-action *benchmark* gap, not owner's personally recorded source qualification. Direct user camera material remains HOLD until separately authorized and accessible. Both lanes still require editorial, factual and rights review; natural lighting, motion blur, content composition, speaker audio/noise, captions, genuine lip-sync, accessible phone presentation, actual independent feature tracking and native destination checks are outside this benchmark. No speech is present; do not claim voice or caption synchronization testing from the silent camera clip. All readiness remains HOLD.

Regression receipt: all 1,000 synthetic matrix scenarios plus 30 core, 5 pacing, 11 detector, 10 visual/regression and 4 seeded-demo tests passed (60 tests).
