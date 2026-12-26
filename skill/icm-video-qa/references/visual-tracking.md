# Visual, surface tracking and readable panel review

## Before rendering
Create deterministic artwork for words, numbers, images and resources. Review each board's WHY/HOW/WHAT and access details if requested. Check exact spelling, locale, date, unit, source and clickable resource separately. Avoid generative text lettering when exact wording matters. Keep an authored master texture and content hash; the physical display and clean detail should use the same approved copy. Do not create independently moving text layers within the screen.

## Camera motion and physical registration
Review the blank source plate frame by frame across each visible surface. Establish real screen edges/corners and the intended texture coordinate system. A perspective transform maps **one fixed planar texture** onto the measured quadrilateral. If a board has three text columns on the same surface, treat the columns as one artwork, not three floating overlays. Use real camera/keyframe evidence, robust visible edge or feature tracking, smooth only spurious noise, and document what was inferred when an edge is clipped or occluded. A screen's letters move in screen pixels as camera perspective changes, but their UV (local screen) positions must never drift. Do not claim ground truth for invisible corners. If source distorts, consider mesh/roto or a clean motivated detail; do not invent a gesture or unseen geometry.

Test actual rendered motion at normal playback. Plot supported edge residuals, e.g. median and p90 source pixels, before/after; inspect full-resolution masks and outliers. An internal fit score is a measurement against observed features, not proof of perfect registration. Fixed sample grid/consistent antialiasing reduce shimmering. Clip to physical screen and source canvas; don't paint letterbox, bezel, hand, sleeve, face or props. Restore foreground using appropriate per-frame mattes; inspect entries, crossings and exits. Mark unknown geometry and unreviewed spans explicitly.

## Details and transitions
Use exactly one readable text version at any instant. If an optical push produces perspective morph or overlapping words, use fixed endpoint fades through a matching neutral backdrop or intentional match cut. Only camera/physical plane moves, not the authored lettering. Use time-derived reading hold (starting heuristic 150 words/minute plus 2 s) and verify at intended device size. For longer URL or data panels, split, simplify authorized copy, or increase hold; create a clickable description for full destinations. For a short headline use a proportional profile rather than arbitrary minimum.
- Inspect transition start, thirds, middle and end, stable detail, exit and neighboring camera frames.
- Check placement on actual physical surface, no duplicated/ghost words, no overflow or clipping, consistent typography and safe zones.
- Measure all declared stable holds, but pixel/luma stability of downscaled frames is merely triage; it cannot prove correct text or a perfectly tracked physical surface.
- Preserve unrelated portions by exact decoded-frame/packet parity if feasible; if retimed, recheck timing and reading holds with actual voice.
