# Audio, accessibility, delivery and sources

Use actual recorded audio and approved rights. Keep music and voice permissions explicit; a validly licensed recording/source differs from a newly composed track and a public-domain melody differs from a protected recording. Do not retrieve unauthorized media. For private voice tests require permission and owner listening; never treat a similarity score or ASR as owner approval. Natural pauses, emphasis, voice identity, expression, clean speech intelligibility and lip/gesture sync need human listening and visual review.

The probe reads streams, measured frame time, clipping indicators and optional duration difference. These cannot establish lip sync, speech text, intelligibility, true peak, LUFS or artistic quality. Use a calibrated meter and the actual approved profile; EBU R128 applies to its broadcast normalization context, not every social video. Use known synchronization anchors at beginning/middle/end, timestamp aligned cue map and actual recorded speech. Keep audio permissions separate from media approval. A silent visual review is not a narrated or published master.

For accessibility inspect actual captions, timing, readable text, contrast, target device UI overlays, transcript and essential visual/sound meaning. A 4.5:1 contrast heuristic for ordinary text references WCAG accessibility guidance; a video being readable alone does not certify WCAG compliance. Use current target requirements for captions and flashing content, avoid risky strobing, and seek specialist review when necessary.

Publication is separate from QA. Read the exact account, target type, native visibility, final caption/cover and approved resource description. Confirm per-destination requirements against the platform and current account before uploading. Save native receipt and verify actual playback and visibility; one platform's success is not another's. Never retry uncertain sends or erase originals to make a clean ledger.

## Primary references (reviewed for terminology, not reproduced)
- [FFprobe official manual](https://ffmpeg.org/ffprobe.html): structured stream data and inspection.
- [FFmpeg official filters](https://ffmpeg.org/ffmpeg-filters.html): audio/video analysis, black-frame and loudness measurement options. Check installed capabilities; do not guess filter support.
- [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/): contrast, prerecorded captions, visual alternatives and flashing considerations where applicable.
- [EBU R128](https://tech.ebu.ch/publications/r128): broadcast-specific loudness normalization; not a universal internet preset.
- [Jake Van Clief — ICM](https://github.com/RinDig/Interpretable-Context-Methodology): folder-oriented, stage-specific context approach; this pack is independently authored.
