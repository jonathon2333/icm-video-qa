"""Independent opening-hook editorial evidence check, not a semantic detector.

The standalone plan and the Content Repurposing Tool v0.1.1 hook-candidates/1
receipt share a small data contract. No import or external service required.
"""
import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

CRITERIA = ("audience_relevance", "immediate_clarity", "visible_or_audible_proof",
            "truth_and_context", "delivered_payoff", "phone_accessibility")
SHORT = {"tiktok", "youtube-short", "instagram-reel", "facebook-reel", "linkedin-video"}
PROFILES = SHORT | {"youtube-long"}
APPROACHES = {"result-first", "problem-solution", "curiosity-contrast",
              "participation", "series-return", "comfort-ritual", "niche-specific"}
DELIVERY = {"recorded-speech", "visual-overlay", "cover-title", "visual-action"}


class Hold(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Hold(message)


def nonempty(value, field):
    require(isinstance(value, str) and bool(value.strip()), "missing " + field)
    return value.strip()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def sha_string(value, label):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "invalid " + label)


def number(value, label):
    require(type(value) in (int, float) and math.isfinite(value), "invalid " + label)
    return float(value)


def read(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f)


def write(path, result, inputs):
    dest = Path(path).resolve()
    require(all(dest != Path(src).resolve() for src in inputs if src), "receipt must not overwrite input")
    with dest.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def inspect_video(path):
    path = Path(path)
    require(path.is_file(), "local video missing")
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                             "-of", "json", str(path.resolve())], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    info = json.loads(result.stdout)
    videos = [s for s in info.get("streams", []) if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic", 0)]
    require(len(videos) == 1, "missing or ambiguous video stream")
    stream = videos[0]
    raw = stream.get("duration")
    if raw in (None, "N/A"):
        raw = info.get("format", {}).get("duration")
    duration = float(raw)
    require(math.isfinite(duration) and duration > 0, "invalid video duration")
    return duration, {"width": stream.get("width"), "height": stream.get("height"),
                      "audio_streams": sum(s.get("codec_type") == "audio" for s in info["streams"])}


def windows(profile, duration):
    require(profile in PROFILES, "unsupported video profile; LIVE needs separate human workflow")
    if profile in SHORT:
        return {"subject_by": min(duration, 1 if profile == "youtube-short" else 2),
                "promise_by": min(duration, 3), "proof_preview_by": min(duration, 6)}
    return {"subject_by": min(duration, 5), "promise_by": min(duration, 30),
            "proof_preview_by": min(duration, 30)}


def validate_variants(variants, selected):
    require(isinstance(variants, list) and 1 <= len(variants) <= 3, "one to three approved alternatives required")
    ids, messages, approaches = set(), set(), set()
    for variant in variants:
        vid = nonempty(variant.get("id"), "variant id")
        wording = nonempty(variant.get("text"), "hook wording")
        approach = variant.get("approach")
        require(vid not in ids and wording.casefold() not in messages, "duplicate hook/title")
        require(approach in APPROACHES and approach not in approaches, "duplicate/unknown hook approach")
        require(len(wording) <= 85 and len(wording.split()) <= 12, "house text budget exceeded")
        require(variant.get("delivery") in DELIVERY, "unsupported hook delivery")
        for field in ("fact_id", "evidence", "visual_plan", "payoff_plan", "hypothesis"):
            nonempty(variant.get(field), field)
        ids.add(vid)
        messages.add(wording.casefold())
        approaches.add(approach)
    require(selected in ids, "chosen variant missing")


def create_plan(video, source, brief):
    """Standalone QA path, with actual SHA-bound local source and export."""
    for field in ("source_reference", "brand_id", "account_alias", "viewer_goal"):
        nonempty(brief.get(field), field)
    require(brief.get("source_approved") is True, "source approval missing")
    require(brief.get("schema") == "video-qa-hook-brief/1", "unknown hook brief")
    require(brief.get("source_sha256") == sha(source), "approved source digest mismatch")
    duration, _ = inspect_video(video)
    validate_variants(brief.get("variants"), brief.get("selected_id"))
    binding = {"source_sha256": sha(source), "source_reference": brief["source_reference"],
               "export_sha256": sha(video), "profile": brief.get("profile"),
               "account_alias": brief["account_alias"], "brand_id": brief["brand_id"]}
    result = {"schema": "video-qa-hook-plan/1", "binding": binding,
              "duration_seconds": duration, "viewer_goal": brief["viewer_goal"],
              "variants": brief["variants"], "selected_id": brief["selected_id"],
              "house_windows_seconds": windows(binding["profile"], duration),
              "status": "HOLD — ACTUAL EDITORIAL REVIEW REQUIRED", "publish": "NOT AUTHORIZED"}
    result["candidate_digest"] = digest(result)
    return result


def analyze(video, plan, review, *, source=None, editor_receipt=None, review_sha256=None):
    """Validate independent evidence against the actual output; never grade semantics."""
    body = dict(plan)
    h = body.pop("candidate_digest", None)
    require(h == digest(body), "candidate digest mismatch")
    schema = plan.get("schema")
    require(schema in ("hook-candidates/1", "video-qa-hook-plan/1"), "unsupported hook plan")
    bind = plan["binding"]
    for key in ("source_sha256", "export_sha256"):
        sha_string(bind.get(key), key)
    require(sha(video) == bind["export_sha256"], "different final export")
    require(source is not None and sha(source) == bind["source_sha256"], "approved source unavailable or different")
    for key in ("brand_id", "account_alias"):
        nonempty(bind.get(key), key)
    if schema == "hook-candidates/1":
        for key in ("source_input_sha256", "plan_sha256", "manifest_sha256", "dedup_key"):
            sha_string(bind.get(key), key)
    else:
        nonempty(bind.get("source_reference"), "source reference")
        require(editor_receipt is None, "editor receipt is not for standalone plan")
    duration, media = inspect_video(video)
    planned = number(plan.get("duration_seconds"), "plan duration")
    # A local render can differ modestly at stream frame/packet boundaries.
    require(planned > 0 and abs(planned-duration) <= 0.15, "export duration differs from planned clip")
    cap = min(planned, duration)
    declared = windows(bind["profile"], planned)
    require(declared == plan.get("house_windows_seconds"), "inconsistent house timing profile")
    validate_variants(plan.get("variants"), plan.get("selected_id"))
    nonempty(plan.get("viewer_goal"), "viewer goal")
    require(review.get("schema") == "hook-editorial-review/1", "bad review schema")
    require(review.get("candidate_digest") == h and review.get("export_sha256") == bind["export_sha256"]
            and review.get("selected_id") == plan["selected_id"], "review belongs to different plan/export/variant")
    require(review.get("review_mode") in ("human", "AI-assisted human-reviewed") and review.get("human_review_completed") is True,
            "actual human review incomplete")
    for key in ("reviewer", "reviewed_at"):
        nonempty(review.get(key), key)
    timings = {}
    for key in ("subject", "promise", "proof_preview", "payoff"):
        obs = review.get("timings", {}).get(key, {})
        sec = number(obs.get("second"), key)
        require(0 <= sec < cap, key + " outside actual final video")
        nonempty(obs.get("observation"), key + " observation")
        timings[key] = sec
    require(timings["payoff"] >= timings["promise"], "payoff precedes promise")
    flags = [key + " later than house window" for key in ("subject", "promise", "proof_preview")
             if timings[key] > declared[key + "_by"]]
    if flags:
        nonempty(review.get("pacing_exception"), "reason for slower pacing")
    scores = {}
    for key in CRITERIA:
        crit = review.get("criteria", {}).get(key, {})
        score = crit.get("score")
        require(type(score) is int and score in (0, 1, 2), "missing/invalid manual score " + key)
        nonempty(crit.get("evidence"), key + " evidence")
        scores[key] = score
    ready = (all(scores[k] == 2 for k in ("truth_and_context", "delivered_payoff",
                                         "phone_accessibility", "visible_or_audible_proof"))
             and min(scores.values()) >= 1 and sum(scores.values()) >= 10)
    editor_match = None
    if editor_receipt is not None:
        require(editor_receipt.get("schema") == "hook-review-receipt/1", "bad editor receipt")
        require(editor_receipt.get("binding") == bind and editor_receipt.get("candidate_digest") == h
                and editor_receipt.get("selected_id") == plan["selected_id"], "editor receipt scope mismatch")
        require(review_sha256 and editor_receipt.get("review_sha256") == review_sha256, "editor review bytes differ")
        require(editor_receipt.get("scores") == scores and editor_receipt.get("editorial_score") == sum(scores.values())
                and editor_receipt.get("timing_flags") == flags and editor_receipt.get("maximum_score") == 12,
                "editor receipt metrics/draft review disagree")
        expect = "EDITORIAL HOOK REVIEW RECORDED — DRAFT ONLY" if ready else "HOLD — REVISE EDITORIAL HOOK"
        require(editor_receipt.get("status") == expect and editor_receipt.get("publish") == "NOT AUTHORIZED", "editor receipt decision disagrees")
        editor_match = True
    return {"schema": "video-qa-hook-diagnostic/1", "export_sha256": bind["export_sha256"],
            "source_sha256": bind["source_sha256"], "candidate_digest": h,
            "review_sha256": review_sha256, "profile": bind["profile"], "selected_id": plan["selected_id"],
            "duration_seconds": duration, "video": media, "scores": scores,
            "editorial_score": sum(scores.values()), "maximum_score": 12, "timing_flags": flags,
            "observed_timestamps": timings, "editor_receipt_consistent": editor_match,
            "status": "REVIEW_EVIDENCE_RECORDED" if ready else "HOLD — REVISE EDITORIAL HOOK",
            "limits": "Checks exact source/export bytes, duration and consistency of supplied human observations; not actual semantic detection, predictive reach, matrix PASS, entire-video approval, or publication authority.",
            "publish": "NOT AUTHORIZED"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("video", type=Path); p.add_argument("source", type=Path)
    p.add_argument("brief", type=Path); p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("review")
    p.add_argument("video", type=Path); p.add_argument("source", type=Path)
    p.add_argument("plan", type=Path); p.add_argument("review", type=Path)
    p.add_argument("--editor-receipt", type=Path); p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            result = create_plan(args.video, args.source, read(args.brief))
            write(args.out, result, [args.video, args.source, args.brief])
            return 0
        result = analyze(args.video, read(args.plan), read(args.review), source=args.source,
                         editor_receipt=read(args.editor_receipt) if args.editor_receipt else None,
                         review_sha256=sha(args.review))
        write(args.out, result, [args.video, args.source, args.plan, args.review, args.editor_receipt])
        return 0 if result["status"] == "REVIEW_EVIDENCE_RECORDED" else 2
    except (Hold, KeyError, TypeError, ValueError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        print("HOLD: " + str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
