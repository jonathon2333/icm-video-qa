# Audio ending QA — Dec. 27, 2026
Private v1.6.0 candidate; no publication or active workflow change.

## Reproduced gap
Exact v1.5.0 public baseline ran its existing mechanical probe on two authorized 57.75-second owner-provided media exports: the original and an independently prepared technical tail-silence edit. Both had audio present, clean decode and 0 full-scale clipped-sample fraction. Metadata A/V duration differences were 0 and 0.02 seconds respectively; neither existing receipt measured the final tail peak. Thus the baseline could not distinguish the quiet-ending requirement using the existing measurements alone. This is a narrow measurement gap, not an existing release gate failure.

## New actual measurements (not speech or publication approval)
Test plan applied independently to each exact hash: final 0.150 seconds at source 48 kHz stereo (7,200 frames, 14,400 samples); explicit benchmark test threshold -55 dBFS; stream/decoded-duration tolerance 0.05 seconds. These are explicitly selected benchmark parameters, not universal thresholds or a representation of the original user's editorial intention.

| Technical-only item | Final sample peak | Tail RMS | A/V end difference | Technical result |
|---|---:|---:|---:|---|
| Owner-authorized original | -45.905 dBFS | -56.882 dBFS | 0.000s | exceeds declared peak limit |
| Earlier authorized tail-silence diagnostic | digital zero | digital zero | 0.020s | within declared limit |

Both receipts retain `HOLD_SPEECH_BOUNDARY_UNVERIFIED`. The original RMS was below -55 dBFS even though its transient peak exceeded that threshold. Digital zero in the edit does not prove the final spoken word was preserved. Neither media file, private filename, exact identity, nor voice data is in this generic candidate. Exact source hashes and diagnostic receipts are retained separately in the owner-private evidence package.

## Controlled fixtures
Four encoded synthetic clips: quiet defined tail, continuous tone, short audio with video continuing, and no audio. Results: within-limit review, exceeds-limit review, timing HOLD, and stream HOLD respectively. Six additional unit cases verify hash binding, invalid/non-finite parameters, stereo transient despite low RMS, exact digital silence and short-tail rejection, incomplete and non-finite PCM. Ten tests passed. Existing 74 tests and 1,000 synthetic routing cases rerun unchanged. Synthetic fixtures are not real footage.

## Limits
One audio and one non-attached video stream with finite duration/start metadata are required. FFmpeg fully decodes PCM float into a temporary local file; no resampling/downmixing, no output media, no speech recognition, no repair. End-time metadata and decoded length consistency are checked, not true audiovisual synchronization or arbitrary timestamp discontinuity. No oversampled true peak, perceptual loudness, intelligibility, actual last-word or rights/approval claim. Reviewers must explicitly establish creative ending requirements and evaluate complete playback independently.
