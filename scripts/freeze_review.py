#!/usr/bin/env python3
"""Pair measured freeze intervals and compare to a hash-bound declared static-hold plan.

Classification is triage only: it never certifies creative intent or authorizes an edit.
A trailing event is open when FFmpeg does not report an end.
"""
import math
import re

def number(v):
    if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
        raise ValueError("expected finite nonnegative timestamp")
    return float(v)

def validate_plan(plan, artifact_sha):
    if not isinstance(artifact_sha, str) or not re.fullmatch(r"[0-9a-f]{64}",artifact_sha) or not isinstance(plan, dict) or plan.get("artifact_sha256") != artifact_sha:
        raise ValueError("hold plan does not identify this exact artifact")
    holds = plan.get("declared_holds")
    if not isinstance(holds, list):
        raise ValueError("declared_holds must be a list")
    result = []
    for h in holds:
        if not isinstance(h, dict) or not isinstance(h.get("reason"), str) or not h["reason"].strip():
            raise ValueError("each hold needs an independently supplied reason")
        a, b = number(h.get("start_s")), number(h.get("end_s"))
        if a >= b or (result and a < result[-1][1]):
            raise ValueError("hold spans must be sorted, nonoverlapping and positive")
        result.append((a, b, h["reason"]))
    return result

def parse_events(log):
    """Keep order, signs and scientific notation; fail closed on ambiguous events."""
    events = re.findall(r"lavfi\.freezedetect\.freeze_(start|duration|end):\s*(\S+)", log)
    values = {"start":[], "duration":[], "end":[]}
    expected = "start"
    for kind, token in events:
        if kind != expected:
            raise ValueError("unexpected FFmpeg freeze event order")
        try: value=number(float(token))
        except ValueError as e: raise ValueError("invalid FFmpeg freeze timestamp") from e
        values[kind].append(value)
        expected={"start":"duration","duration":"end","end":"start"}[kind]
    if expected == "end":
        raise ValueError("incomplete reported freeze duration/end pair")
    pair_intervals(values["start"],values["end"],values["duration"])
    return values

def pair_intervals(starts, ends, durations):
    starts, ends, durations = ([number(x) for x in seq] for seq in (starts, ends, durations))
    if len(ends) != len(durations) or len(starts) not in (len(ends), len(ends)+1):
        raise ValueError("ambiguous FFmpeg freeze event counts")
    results = []
    for i, a in enumerate(starts):
        b = ends[i] if i < len(ends) else None
        if (results and (results[-1]["end_s"] is None or a < results[-1]["end_s"])) or (
            b is not None and (b <= a or not math.isclose(b-a,durations[i],rel_tol=1e-6,abs_tol=max(1e-5,5e-6*max(a,b,durations[i]))))
        ):
            raise ValueError("inconsistent FFmpeg freeze events")
        results.append({"start_s":a,"end_s":b,"duration_s":durations[i] if b is not None else None})
    return results

def classify(intervals, plan, artifact_sha):
    holds=validate_plan(plan, artifact_sha)
    result=[]
    for interval in intervals:
        a,b=interval["start_s"],interval["end_s"]
        row=dict(interval)
        if b is None:
            row.update(category="HOLD_OPEN_END",covered=[],uncovered=None,
                       action="Inspect from detected start through final decoded frame; no measured endpoint.")
        else:
            covered=[]
            for lo,hi,why in holds:
                left,right=max(lo,a),min(hi,b)
                if left<right:covered.append({"start_s":left,"end_s":right,"reason":why})
            uncovered=[]; cursor=a
            for h in covered:
                if cursor<h["start_s"]:uncovered.append({"start_s":cursor,"end_s":h["start_s"]})
                cursor=h["end_s"]
            if cursor<b:uncovered.append({"start_s":cursor,"end_s":b})
            category="DECLARED_HOLD_REVIEW" if not uncovered else ("PARTIAL_HOLD_REVIEW" if covered else "UNPLANNED_FREEZE_REVIEW")
            row.update(category=category,covered=covered,uncovered=uncovered,
                       action="Confirm intended reading hold and frame evidence." if not uncovered else
                       "Inspect each uncovered span against intended motion; verify before any correction.")
        result.append(row)
    return {"status":"REVIEW_REQUIRED","intervals":result,
            "note":"Declared holds are input assertions, not independently verified creative intent. No automatic pass, fail or cut. FFmpeg starts/ends are detector estimates; unreported tail ends stay HOLD."}
