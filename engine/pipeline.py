"""The Channel Pipeline — the ordered stage machine that is the spine of TVL Studio.

The whole channel workflow, one stage at a time, each with a gate:

    keyword research -> competitor analysis -> thumbnail review -> script ideas
    -> script (+ prompts + VO + intent) -> predictability (frozen) -> thumbnail
    -> video creation -> approval -> upload (title/description/tags)

A stage cannot advance until its gate passes. The canon gate blocks a Tier-1
violating script; the predictability stage freezes the forecast. This is the
repeatable system: every episode runs the same chain, and the gates make the
outcome predictable.

Pure functions + atomic saves; the desktop board, the agent tools and the
dashboard API all read the same state.
"""
from __future__ import annotations

from . import canon_gate, models, predictability, storyboard

STAGES = [
    {"id": "setup",              "label": "Setup (channel · branding · models · cost)"},
    {"id": "keyword_research",   "label": "Keyword research"},
    {"id": "competitor_analysis","label": "Competitor analysis"},
    {"id": "thumbnail_review",   "label": "Thumbnail review"},
    {"id": "script_ideas",       "label": "Script ideas"},
    {"id": "script",             "label": "Script + prompts + VO + intent"},
    {"id": "predictability",     "label": "Predictability (frozen)"},
    {"id": "thumbnail",          "label": "Thumbnail"},
    {"id": "video",              "label": "Video creation"},
    {"id": "approval",           "label": "Approval"},
    {"id": "upload",              "label": "Upload"},
]
STAGE_IDS = [s["id"] for s in STAGES]

# The channel dropdown. Channel A is the working name (final name TBD by Lisa).
CHANNELS = [
    {"id": "channel-a", "name": "Channel A (name TBD)", "brand": "script-driven"},
]


def ensure_pipeline(proj: dict) -> dict:
    """Add/refresh the pipeline array on a project (idempotent, migrates old projects)."""
    by_id = {s["id"]: dict(s) for s in (proj.get("pipeline") or [])}
    proj["pipeline"] = []
    for spec in STAGES:
        st = by_id.get(spec["id"], {"id": spec["id"], "label": spec["label"]})
        st.setdefault("label", spec["label"])
        st.setdefault("status", "not_started")
        st.setdefault("output", {})
        st.setdefault("gate", {})
        proj["pipeline"].append(st)
    return proj


def _gate(stage_id: str, output: dict, proj: dict) -> dict:
    """Return {pass, reason} for a stage's output."""
    o = output or {}
    if stage_id == "setup":
        ok = bool(o.get("channel")) and bool(o.get("brand"))
        return {"pass": ok, "reason": f"channel {o.get('channel')}, brand {o.get('brand')}"}
    if stage_id == "keyword_research":
        kws = o.get("keywords") or []
        return {"pass": len(kws) >= 1, "reason": f"{len(kws)} keyword(s)"}
    if stage_id == "competitor_analysis":
        comps = o.get("competitors") or []
        best = max((c.get("outlier_ratio", 0) for c in comps), default=0)
        return {"pass": best >= 3, "reason": f"best outlier ratio {best}:1 (need 3:1)"}
    if stage_id == "thumbnail_review":
        d = o.get("density")
        c = o.get("contrast")
        ok = (d is not None and 2 <= d <= 4) and (c is not None and c >= 4.5)
        return {"pass": ok, "reason": f"density {d} (2-4), contrast {c} (>=4.5)"}
    if stage_id == "script_ideas":
        s = o.get("seed_score", 0)
        return {"pass": s >= 60, "reason": f"seed score {s} (need >=60)"}
    if stage_id == "script":
        r = canon_gate.check(proj.get("script", ""), season=int(o.get("season", 1)))
        return {"pass": r["pass"], "reason": "canon gate PASS" if r["pass"]
                else f"canon gate FAIL: {[f['rule'] for f in r['findings']]}"}
    if stage_id == "predictability":
        try:
            p = predictability.predict(proj)
        except Exception as exc:  # noqa: BLE001
            return {"pass": False, "reason": f"prediction error: {exc}"}
        g = p["kpis"]["gates"]
        ok = all(g.values())
        return {"pass": ok, "reason": f"score {p['score']['total']}, AVD {p['kpis']['predicted_avd_pct']}%, gates {g}"}
    if stage_id == "thumbnail":
        s = o.get("thumbnail_score", 0)
        return {"pass": s >= 55, "reason": f"thumbnail score {s} (need >=55)"}
    if stage_id == "video":
        ok = bool(proj.get("film")) or (o.get("asset_score", 0) >= 70)
        return {"pass": ok, "reason": "film rendered" if proj.get("film")
                else f"asset score {o.get('asset_score', 0)} (need >=70)"}
    if stage_id == "approval":
        return {"pass": bool(o.get("approved")), "reason": "approved by Lisa" if o.get("approved") else "awaiting Lisa"}
    if stage_id == "upload":
        ok = all(o.get(k) for k in ("title", "description", "tags"))
        return {"pass": ok, "reason": "title/description/tags present" if ok else "missing title/description/tags"}
    return {"pass": True, "reason": ""}


def _next_action(stage_id: str, proj: dict) -> dict:
    pid = proj["id"]
    if stage_id == "setup":
        return {"action": "setup",
                "then": f"studio_advance_stage(project={pid!r}, stage='setup', data={{'channel': 'channel-a', 'brand': 'script-driven'}})"}
    if stage_id == "video":
        return storyboard.next_action(proj)
    if stage_id == "script":
        return {"action": "canon_gate", "then": f"studio_advance_stage(project={pid!r}, stage='script', data={{'season': 1}})"}
    if stage_id == "predictability":
        return {"action": "freeze_prediction", "then": f"studio_advance_stage(project={pid!r}, stage='predictability', data={{}})"}
    if stage_id == "approval":
        return {"action": "approval", "then": f"studio_advance_stage(project={pid!r}, stage='approval', data={{'approved': True}})"}
    return {"action": stage_id, "then": f"studio_advance_stage(project={pid!r}, stage={stage_id!r}, data=<output>)"}


def status(proj: dict) -> dict:
    """The pipeline view: every stage's status + the current stage + next_action."""
    ensure_pipeline(proj)
    current = next((s for s in proj["pipeline"] if s["status"] != "done"), None)
    if current is None:
        current = proj["pipeline"][-1]
    return {"stages": [{k: s.get(k) for k in ("id", "label", "status", "gate")} for s in proj["pipeline"]],
            "current": current["id"],
            "next_action": _next_action(current["id"], proj),
            "progress": f"{sum(1 for s in proj['pipeline'] if s['status']=='done')}/{len(proj['pipeline'])}"}


def advance(project_id: str, stage_id: str, data: dict | None = None) -> dict:
    """Set a stage's output, run its gate, mark done/blocked, save. Returns pipeline status."""
    proj = storyboard.load(project_id)
    ensure_pipeline(proj)
    if stage_id not in STAGE_IDS:
        raise ValueError(f"unknown stage {stage_id!r}")
    st = next(s for s in proj["pipeline"] if s["id"] == stage_id)
    if data:
        st["output"] = {**st.get("output", {}), **data}
    if stage_id == "setup":
        st["output"]["cost"] = models.estimate(len(proj.get("shots", [])),
                                               st["output"].get("models"), minutes=3.0)
    if stage_id == "predictability":
        st["output"] = {"frozen": predictability.predict(proj)["frozen_prediction"]}
    gate = _gate(stage_id, st["output"], proj)
    st["gate"] = gate
    st["status"] = "done" if gate["pass"] else "blocked"
    storyboard.save(project_id, proj)
    return status(proj)


def save(project_id: str, proj: dict) -> None:
    storyboard.save(project_id, proj)
