# Display geometry qualification — 2026-12-28

A prior user report of a sideways short motivates this bounded check. The
actual affected clip was not available or inspected. This is a controlled
synthetic encoded fixture, not a real user-footage repair or publication.

Baseline public v1.6.2 commit d5beff4540486e6bd573dd936a136a1f3a7a745c.
Python 3.12.16 and FFmpeg 7.1.6. Using the existing FFmpeg:
```sh
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=12 -t 1 -c:v libx264 -pix_fmt yuv420p flat.mp4
ffmpeg -v error -display_rotation 90 -i flat.mp4 -c copy rotated.mp4
ffmpeg -v error -i rotated.mp4 -frames:v 1 display.png
```
FFprobe reports coded 320×240 and display rotation 90; actual FFmpeg decoded PNG
IHDR is independently 240×320. Exact same media, two delivery profiles:

| Check | Baseline landscape | Candidate landscape | Candidate portrait |
|---|---|---|---|
| Width | PASS (false) | FAIL | PASS |
| Height | PASS (false) | FAIL | PASS |
| Display aspect | PASS (false) | FAIL | PASS |

Candidate also tests unchanged flat geometry, non-square SAR inversion, matrix
conflicts, unsupported tag-only input, missing entries, reflection, scale and
non-right-angle rotation HOLD. Uses only standard-library arithmetic and existing
FFmpeg; no extra decoder. This is a genuine decoded-media geometry observation on
synthetic footage; it is not semantic orientation, reflection perception,
physical phone or platform rendering proof. Exact unit rotation matrices only;
other transforms conservatively HOLD. The width/height profile now means oriented
pixels, so users needing stored raster should review diagnostic coded dimensions.
Retain prior v1.6.2; no installed/production changes.
