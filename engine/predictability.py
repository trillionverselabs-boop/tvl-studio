"""Predictability engine — the frozen-prediction model, inside TVL Studio.

Turns a project's script (shots + lines + intents) into the numbers that make
the outcome predictable: a 0-100 script score, predicted AVD / completion /
rehook-lift, the predicted views multiple, and a frozen prediction card. Pure
and deterministic — the same script always yields the same prediction.

Doctrine: docs/METRICS-AND-SCORING.md (Script score = Hook 40 / Structure 30 /
Clarity 30; composite prediction; gates) + docs/CIA-OF-AI-NUMERIC.md
(multiple = 0.3 + score/100 * 1.7) + the retention-craft curve model.

Everything is `estimated` until the video publishes and the real retention
curve comes back. The frozen prediction is the Archive-Δ device.
"""
from __future__ import annotations

import re

WPS = 2.55          # words per second, cinematic narration pace (~153 wpm)
LINE_GAP = 0.35     # s between lines (beat)
SHOT_PAD = 2.0      # s breath per scene (push-in hold, music duck)

R0 = 0.97           # cold-open retention
LAM = 0.011         # baseline decay /s (niche prior; calibrated after publish)
BUMP_REHOOK = 0.055
BUMP_PAYOFF = 0.040
BUMP_TWIST = 0.045
BUMP_SIGMA = 7.0

# Intent/beat keywords -> beat kind. The per-line narrative intent doubles as
# the retention beat tag, so the script itself drives the prediction.
BEAT_KEYWORDS = [
    ("hook", "hook"), ("promise", "promise"), ("open loop", "loop"),
    ("interrupt", "interrupt"), ("rehook", "rehook"), ("re-hook", "rehook"),
    ("payoff", "payoff"), ("pay-off", "payoff"), ("twist", "twist"),
    ("endcard", "endcard"), ("end card", "endcard"),
]


def _words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text or ""))


def shot_durations(shots: list[dict]) -> list[dict]:
    rows, t = [], 0.0
    for s in shots:
        words = sum(_words(l.get("text", "")) for l in s.get("lines", []))
        n = max(1, len(s.get("lines", [])))
        dur = words / WPS + LINE_GAP * (n - 1) + SHOT_PAD
        rows.append({"id": s["id"], "words": words, "lines": n,
                     "start": round(t, 2), "dur": round(dur, 2)})
        t += dur
    return rows


def derive_beats(shots: list[dict], timeline: list[dict]) -> list[tuple[str, str]]:
    """Beat per shot: from intent/beat keywords, else positional defaults."""
    kinds = {}
    for s in shots:
        blob = " ".join(
            [l.get("intent", "") for l in s.get("lines", [])] +
            [s.get("action", ""), (s.get("lines") or [{}])[0].get("text", "")]
        ).lower()
        for kw, kind in BEAT_KEYWORDS:
            if kw in blob:
                kinds[s["id"]] = kind
                break
    n = len(shots)
    out = []
    for i, s in enumerate(shots):
        k = kinds.get(s["id"])
        if not k:
            if i == 0:
                k = "hook"
            elif i == 1 and n > 2:
                k = "promise"
            elif i == n - 1:
                k = "endcard"
            elif abs(i - n // 2) <= 1:
                k = "rehook"
            else:
                k = "payoff"
        out.append((s["id"], k))
    return out


def retention_curve(timeline: list[dict], T: float, beats: list[tuple[str, str]],
                    steps: int = 181, use_bumps: bool = True) -> list[float]:
    bumps = []
    if use_bumps:
        bmap = dict(beats)
        for row in timeline:
            k = bmap.get(row["id"])
            if k == "rehook":
                bumps.append((row["start"] + row["dur"] / 2, BUMP_REHOOK))
            elif k == "payoff":
                bumps.append((row["start"] + row["dur"] / 2, BUMP_PAYOFF))
            elif k == "twist":
                bumps.append((row["start"] + row["dur"] / 2, BUMP_TWIST))
    curve = []
    for i in range(steps):
        t = T * i / (steps - 1)
        r = R0 * pow(2.718281828, -LAM * t)
        for c, amp in bumps:
            r += amp * pow(2.718281828, -((t - c) ** 2) / (2 * BUMP_SIGMA ** 2))
        curve.append(round(min(1.0, r), 4))
    return curve


def score_script(shots, timeline, curve, T, beats) -> dict:
    text = " ".join(l.get("text", "") for s in shots for l in s.get("lines", [])).lower()
    kinds = [k for _, k in beats]
    hook_visual = 5 if any(w in text for w in ("scanner", "red", "glow", "kiosk", "screen")) else 3
    hook = round((hook_visual * 0.4 + 5 * 0.35 + 4 * 0.25) / 5 * 100)
    interrupts = sum(1 for k in kinds if k in ("interrupt", "rehook", "twist"))
    density = interrupts / (T / 60)
    int_score = 5 if density >= 2.0 else (4 if density >= 1.5 else 3)
    rehook_pos = [r["start"] / T for r, k in zip(timeline, kinds) if k == "rehook"]
    rehook_score = 5 if any(0.45 <= p <= 0.70 for p in rehook_pos) else 3
    payoff_score = 5 if _payoff_gaps_ok(kinds, timeline) else 4
    structure = round((int_score * 0.3 + rehook_score * 0.25 + payoff_score * 0.25 + 5 * 0.2) / 5 * 100)
    negations = len(re.findall(r"\b(no|not|never|doesn't|don't|didn't|can't)\b", text))
    neg_score = 5 if negations <= 6 else (4 if negations <= 10 else 3)
    length_fit = 5 if 165 <= T <= 195 else (4 if 150 <= T <= 210 else 3)
    clarity = round((neg_score * 0.35 + 5 * 0.35 + length_fit * 0.30) / 5 * 100)
    total = round(hook * 0.40 + structure * 0.30 + clarity * 0.30)
    return {"hook": hook, "structure": structure, "clarity": clarity, "total": total,
            "detail": {"interrupt_density_per_min": round(density, 2),
                       "rehook_position_pct": [round(p * 100, 1) for p in rehook_pos],
                       "negations": negations, "T_seconds": round(T, 1)}}


def _payoff_gaps_ok(kinds, timeline) -> bool:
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
    return all(45 <= b - a <= 110 for a, b in zip(centers, centers[1:]))


def kpis(curve, T, total, timeline, beats) -> dict:
    def r_at(t):
        i = min(len(curve) - 1, max(0, round(t / T * (len(curve) - 1))))
        return curve[i]
    kinds = dict(beats)
    rehook_t = [r["start"] + r["dur"] / 2 for r in timeline if kinds.get(r["id"]) == "rehook"]
    base = retention_curve(timeline, T, beats, use_bumps=False)
    def b_at(t):
        i = min(len(base) - 1, max(0, round(t / T * (len(base) - 1))))
        return base[i]
    avd_pct = round(sum(curve) / len(curve) * 100, 1)
    mid = curve[round(len(curve) * 0.35):round(len(curve) * 0.65)]
    rehook_lift = None
    if rehook_t:
        c = rehook_t[0]
        rehook_lift = round((r_at(min(T, c + 6)) - b_at(min(T, c + 6))) * 100, 2)
    multiple = round(0.3 + (total / 100) * 1.7, 2)
    return {"predicted_avd_pct": avd_pct, "predicted_avd_seconds": round(avd_pct / 100 * T, 1),
            "early_retention_slope_pts_per_s": round((r_at(30) - r_at(5)) / 25 * 100, 2),
            "mid_stability_index": round(1 - (max(mid) - min(mid)), 3),
            "predicted_completion_pct": round(r_at(T) * 100, 1),
            "rehook_lift_pts": rehook_lift,
            "rehook_at_seconds": [round(c, 1) for c in rehook_t],
            "predicted_multiple_vs_baseline": multiple,
            "gates": {"script_score_min_60": total >= 60,
                      "avd_min_35pct": avd_pct >= 35,
                      "early_slope_not_steep": round((r_at(30) - r_at(5)) / 25 * 100, 2) > -1.2}}


def predict(proj: dict) -> dict:
    """Full prediction for a project. Pure — reads shots/lines/intents."""
    shots = proj.get("shots", [])
    if not shots:
        raise ValueError("project has no shots")
    timeline = shot_durations(shots)
    T = round(sum(r["dur"] for r in timeline), 1)
    beats = derive_beats(shots, timeline)
    curve = retention_curve(timeline, T, beats)
    score = score_script(shots, timeline, curve, T, beats)
    k = kpis(curve, T, score["total"], timeline, beats)
    return {"title": proj.get("name"), "beats": beats, "timeline": timeline,
            "curve": curve, "score": score, "kpis": k,
            "frozen_prediction": {
                "predicted_avd_pct": k["predicted_avd_pct"],
                "predicted_completion_pct": k["predicted_completion_pct"],
                "predicted_multiple_vs_baseline": k["predicted_multiple_vs_baseline"],
                "script_score": score["total"],
                "gates": k["gates"],
            },
            "provenance": "estimated — model output from the script; not a measurement"}
