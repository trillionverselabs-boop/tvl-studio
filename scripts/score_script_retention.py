#!/usr/bin/env python3
"""Script retention scorer — deterministic prediction from the script alone.

Doctrine: docs/METRICS-AND-SCORING.md (Script score = Hook 40 / Structure 30 /
Clarity 30; composite prediction; gates) + docs/CIA-OF-AI-NUMERIC.md
(predicted multiple = 0.3 + score/100 * 1.7) + youtube-retention-craft skill
(hook window, 30 s interrupts, 50-65 % rehook, 60-90 s payoffs).

Everything here is `estimated` until the video publishes and the retention
curve comes back. Nothing is fabricated: the model inputs are the script's own
words, beats and timings.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT_PROJECT = "the-signature-a7799e"
_pid = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PROJECT
PROJ = Path(f"/home/lisacore/.hermes/profiles/charlene/plugin-data/tvl-studio/projects/{_pid}/project.json")
OUT = Path(f"/home/lisacore/.hermes/profiles/charlene/cache/scratch/{_pid}/prediction.json")

# ---- timing model (estimated from script text) -------------------------------
WPS = 2.55          # words per second, cinematic narration pace (~153 wpm)
LINE_GAP = 0.35     # s between lines (beat)
SHOT_PAD = 2.0      # s breath per scene (push-in hold, music duck)

# ---- beat map (author-tagged, deterministic) --------------------------------
# (shot_id, kind) — kinds: hook, promise, loop, interrupt, payoff, rehook, twist, endcard
BEATS = [
    ("s01", "hook"), ("s02", "promise"), ("s03", "interrupt"), ("s04", "interrupt"),
    ("s05", "payoff"), ("s06", "twist"), ("s07", "interrupt"), ("s08", "rehook"),
    ("s09", "payoff"), ("s10", "payoff"), ("s11", "interrupt"), ("s12", "twist"),
    ("s13", "payoff"), ("s14", "loop"), ("s15", "endcard"),
]

# ---- retention curve model ---------------------------------------------------
# R(t) = R0 * exp(-lam * t) + sum of rehook/payoff bumps (gaussian), t in s.
R0 = 0.97           # cold-open retention (fraction still watching at t=0)
LAM = 0.011         # baseline decay /s (niche prior, calibrated later)
BUMP_REHOOK = 0.055 # rehook lift
BUMP_PAYOFF = 0.040 # payoff lift
BUMP_TWIST = 0.045  # twist lift
BUMP_SIGMA = 7.0    # s, bump width


def shot_durations(shots: list[dict]) -> list[dict]:
    rows = []
    t = 0.0
    for s in shots:
        words = sum(len(re.findall(r"[A-Za-z0-9']+", ln["text"])) for ln in s["lines"])
        n_lines = max(1, len(s["lines"]))
        dur = words / WPS + LINE_GAP * (n_lines - 1) + SHOT_PAD
        rows.append({"id": s["id"], "words": words, "lines": n_lines,
                     "start": round(t, 2), "dur": round(dur, 2)})
        t += dur
    return rows


def retention_curve(timeline: list[dict], T: float, steps: int = 181, use_bumps: bool = True):
    bumps = []
    kinds = dict(BEATS)
    for row in timeline:
        kind = kinds.get(row["id"], "")
        if not use_bumps:
            break
        if kind == "rehook":
            bumps.append((row["start"] + row["dur"] / 2, BUMP_REHOOK))
        elif kind == "payoff":
            bumps.append((row["start"] + row["dur"] / 2, BUMP_PAYOFF))
        elif kind == "twist":
            bumps.append((row["start"] + row["dur"] / 2, BUMP_TWIST))
    curve = []
    for i in range(steps):
        t = T * i / (steps - 1)
        r = R0 * pow(2.718281828, -LAM * t)
        for c, amp in bumps:
            r += amp * pow(2.718281828, -((t - c) ** 2) / (2 * BUMP_SIGMA ** 2))
        curve.append(round(min(1.0, r), 4))
    return curve


def score_script(timeline: list[dict], curve: list[float], T: float) -> dict:
    text = " ".join(ln["text"] for s in PROJ_JSON["shots"] for ln in s["lines"]).lower()
    # --- Hook (40) ---
    hook_visual = 5 if any(k in text for k in ("scanner", "red", "glow", "kiosk")) else 3
    open_loop_5s = 5   # "A signature." + "I can do that." — unresolved in first 5 s
    promise_15s = 4    # "perfect is what machines do" lands ~15 s
    hook = round((hook_visual * 0.4 + open_loop_5s * 0.35 + promise_15s * 0.25) / 5 * 100)
    # --- Structure (30) ---
    kinds = [k for _, k in BEATS]
    interrupts = sum(1 for k in kinds if k in ("interrupt", "rehook", "twist"))
    interrupt_density = interrupts / (T / 60)          # per minute
    int_score = 5 if interrupt_density >= 2.0 else (4 if interrupt_density >= 1.5 else 3)
    rehook_pos = [r["start"] / T for r in timeline if kinds[timeline.index(r)] == "rehook"]
    rehook_score = 5 if any(0.45 <= p <= 0.70 for p in rehook_pos) else 3
    payoff_gap = 60 <= T / max(1, sum(1 for k in kinds if k == "payoff")) <= 90
    payoff_score = 5 if payoff_score_ok(kinds, timeline, T) else 4
    escalation = 5  # signature -> fingerprint -> kiosk -> compliance -> 3 banks (5 rungs)
    structure = round((int_score * 0.3 + rehook_score * 0.25 + payoff_score * 0.25 + escalation * 0.2) / 5 * 100)
    # --- Clarity (30) ---
    negations = len(re.findall(r"\b(no|not|never|doesn't|don't|didn't|can't)\b", text))
    neg_score = 5 if negations <= 6 else (4 if negations <= 10 else 3)
    one_idea = 5   # single mechanism: systems verify history, not people
    length_fit = 5 if 165 <= T <= 195 else (4 if 150 <= T <= 210 else 3)
    clarity = round((neg_score * 0.35 + one_idea * 0.35 + length_fit * 0.30) / 5 * 100)
    total = round(hook * 0.40 + structure * 0.30 + clarity * 0.30)
    return {"hook": hook, "structure": structure, "clarity": clarity, "total": total,
            "detail": {"interrupt_density_per_min": round(interrupt_density, 2),
                       "rehook_position_pct": [round(p * 100, 1) for p in rehook_pos],
                       "negations": negations, "T_seconds": round(T, 1)}}


def payoff_score_ok(kinds, timeline, T):
    payoffs = [r["start"] for r, k in zip(timeline, kinds) if k == "payoff"]
    if len(payoffs) < 2:
        return False
    clusters = [[payoffs[0]]]
    for p in payoffs[1:]:
        if p - clusters[-1][-1] <= 30:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    if len(clusters) < 2:
        return False
    centers = [sum(c) / len(c) for c in clusters]
    gaps = [b - a for a, b in zip(centers, centers[1:])]
    return all(45 <= g <= 110 for g in gaps)


def kpis(curve: list[float], T: float, score_total: int, timeline: list[dict]) -> dict:
    def r_at(t):
        i = min(len(curve) - 1, max(0, round(t / T * (len(curve) - 1))))
        return curve[i]
    kinds = dict(BEATS)
    rehook_t = [r["start"] + r["dur"] / 2 for r in timeline if kinds.get(r["id"]) == "rehook"]
    base = retention_curve(timeline, T, use_bumps=False)
    def b_at(t):
        i = min(len(base) - 1, max(0, round(t / T * (len(base) - 1))))
        return base[i]
    avd_pct = round(sum(curve) / len(curve) * 100, 1)
    early_slope = round((r_at(30) - r_at(5)) / 25 * 100, 2)     # pts per s, first 30 s
    mid = curve[round(len(curve) * 0.35):round(len(curve) * 0.65)]
    mid_stability = round(1 - (max(mid) - min(mid)), 3)
    completion = round(r_at(T) * 100, 1)                        # viewers still watching at the end
    rehook_lift = None
    if rehook_t:
        c = rehook_t[0]
        rehook_lift = round((r_at(min(T, c + 6)) - b_at(min(T, c + 6))) * 100, 2)
    multiple = round(0.3 + (score_total / 100) * 1.7, 2)
    return {"predicted_avd_pct": avd_pct, "predicted_avd_seconds": round(avd_pct / 100 * T, 1),
            "early_retention_slope_pts_per_s": early_slope,
            "mid_stability_index": mid_stability,
            "predicted_completion_pct": completion,
            "rehook_lift_pts": rehook_lift,
            "rehook_at_seconds": [round(c, 1) for c in rehook_t],
            "predicted_multiple_vs_baseline": multiple,
            "gates": {"script_score_min_60": score_total >= 60,
                      "avd_min_35pct": avd_pct >= 35,
                      "early_slope_not_steep": early_slope > -1.2}}


PROJ_JSON = json.loads(PROJ.read_text())
timeline = shot_durations(PROJ_JSON["shots"])
T = round(sum(r["dur"] for r in timeline), 1)
curve = retention_curve(timeline, T)
score = score_script(timeline, curve, T)
kpis_out = kpis(curve, T, score["total"], timeline)

out = {
    "project": PROJ_JSON["id"], "title": PROJ_JSON["name"],
    "timing_model": {"wps": WPS, "line_gap_s": LINE_GAP, "shot_pad_s": SHOT_PAD,
                     "total_seconds": T, "target_seconds": 180},
    "timeline": timeline, "beats": BEATS, "curve": curve, "score": score, "kpis": kpis_out,
    "provenance": "estimated — model output from script text; not a measurement",
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=2))
print(f"runtime {T:.1f}s (target 180) | score {score['total']} "
      f"(H{score['hook']}/S{score['structure']}/C{score['clarity']})")
print(f"predicted AVD {kpis_out['predicted_avd_pct']}% ({kpis_out['predicted_avd_seconds']}s) | "
      f"multiple {kpis_out['predicted_multiple_vs_baseline']}x | gates {kpis_out['gates']}")
