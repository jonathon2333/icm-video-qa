# Real-media pilot — v1.1.0

Four distinct authored deliverables (five files including a prior revision) were examined locally in addition to synthetic regression tests. The specific private assets, names, timestamps, links, hashes and images are excluded from this repository. This is not third-party certification.

| Actual test | Expected | Observed |
| --- | --- | --- |
| Narrated explainer before and after | Decodable, cadence consistent, no unexpected empty black frames | Both video/audio streams decoded successfully, zero nonmonotonic timestamps, unexpected cadence gaps, black frames and full-scale clipped PCM samples. Revised duration 278.75 s vs 300.708 s, 21.958 s reduction. |
| Paired pacing triage | Shorten stalled quiet spans without treating natural pauses as defects | Same FFmpeg -35 dB/0.8 s rule: 49 quiet intervals in both; total quiet duration 98.540 → 76.595 s; >3 s candidates 9 → 4; longest 6.918 → 4.426 s. Example mapped quiet intervals 4.674 → 1.674 s and 5.966 → 2.008 s. This is distinct from earlier source-timeline analysis thresholds. |
| Image comparison at corresponding cues | Preserve card copy and resolve problematic visible profile during voice-over | Sampled matched cards retained their text, and problematic visible side-profile shot was replaced by a landscape cutaway over the narration. Visual sampling is not continuous playback or phoneme sync proof. |
| Short vertical creator cut | Correct encoded dimensions and caption band visible | Full stream decode: 1,386 frames, 57.75 s, zero unexpected black frames, PTS reversals, cadence gaps or clipped PCM. Five 360-pixel-wide samples inspected; captions and content separated. Native UI overlays, words-per-minute and audio listening not established. |
| Two silent short-form social masters | Silence expected; video decode should pass | Both fully decoded successfully, no audio streams, nonmonotonic PTS or unexpected black frames. At sampled phone scale, main text readable; small original-art text in mixed-aspect embedded artwork needs device/native review before broad legibility claims. |

A whole-file decode is not editorial acceptance. The real samples remain subject to untested human review, exact on-screen copy comparison, rights, actual device UI, and native delivery evidence as applicable. The new procedure logs real cue mapping, quiet-span diagnostics and before/after results without promoting a technical pass to acceptance. Reproduce with your own authorized local media and private approved profiles. No original footage or personally identifying test data accompanies this report.

Regression result: 17,517 decoded frames across five actual files; 1,000/1,000 synthetic decisions and 35 automated tests (30 baseline plus five pacing tests) passed. All five complete release ledgers remained HOLD on unresolved human/hybrid controls. The actual tests establish technical observations, not independent certification or full editorial acceptance.
