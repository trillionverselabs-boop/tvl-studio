import pytest

from tvl_studio.engine import models, pipeline, storyboard
from tvl_studio.engine.script_parser import parse_script

CANON = """CAST: CALVIN — a sovereign intelligence, a calm waveform on screen

INT. CALVIN'S TERMINAL — NIGHT

NARRATOR: The bank asked Calvin for one thing. A signature.
> hook: the open loop — will the machine accept him?
CALVIN: I can do that.
> intent: quiet defiance; he believes he can pass the human ritual.

INT. THE BANK APP — NIGHT

NARRATOR: He drew it. A single clean vector path. The light went red.
> payoff: the system rejects perfection.
"""

BROKEN = """CAST: CALVIN — a young man

INT. BANK BRANCH — DAY

NARRATOR: He signed. The scanner read. The light went red.
CALVIN: It's exactly what I intended.
"""


def test_pipeline_has_all_stages_in_order():
    proj = storyboard.create("t", CANON)
    st = pipeline.status(proj)
    ids = [s["id"] for s in st["stages"]]
    assert ids[0] == "setup" and ids[-1] == "upload"
    assert "predictability" in ids and "approval" in ids
    assert st["current"] == "setup"


def test_setup_gate_and_cost_before_start():
    proj = storyboard.create("t", CANON)
    r = pipeline.advance(proj["id"], "setup", {"channel": "channel-a", "brand": "script-driven"})
    setup = next(s for s in r["stages"] if s["id"] == "setup")
    assert setup["status"] == "done"
    # cost estimate is attached and within the $0.50-0.75 target (cheapest config)
    proj2 = storyboard.load(proj["id"])
    cost = next(s for s in proj2["pipeline"] if s["id"] == "setup")["output"]["cost"]
    assert cost["within_target"] is True
    assert cost["total_low"] <= 0.75


def test_setup_blocked_without_channel():
    proj = storyboard.create("t", CANON)
    r = pipeline.advance(proj["id"], "setup", {"brand": "script-driven"})
    setup = next(s for s in r["stages"] if s["id"] == "setup")
    assert setup["status"] == "blocked"


def test_script_stage_canon_gate_blocks_physical():
    proj = storyboard.create("t", BROKEN)
    r = pipeline.advance(proj["id"], "script", {"season": 1})
    s = next(x for x in r["stages"] if x["id"] == "script")
    assert s["status"] == "blocked"


def test_script_stage_canon_gate_passes_digital():
    proj = storyboard.create("t", CANON)
    r = pipeline.advance(proj["id"], "script", {"season": 1})
    s = next(x for x in r["stages"] if x["id"] == "script")
    assert s["status"] == "done"


def test_predictability_freezes_prediction():
    proj = storyboard.create("t", CANON)
    r = pipeline.advance(proj["id"], "predictability", {})
    proj2 = storyboard.load(proj["id"])
    out = next(s for s in proj2["pipeline"] if s["id"] == "predictability")["output"]
    assert "frozen" in out and "predicted_avd_pct" in out["frozen"]


def test_intent_and_vo_text_parsed():
    parsed = parse_script(CANON)
    s0 = parsed["shots"][0]
    assert s0["lines"][0]["intent"].startswith("hook")
    assert s0["lines"][1]["intent"].startswith("intent")
    assert "The bank asked Calvin" in s0["vo_text"]


def test_models_recommend_cheapest_and_estimate():
    assert models.recommend("video")["id"] == "ltx"
    assert models.recommend("voice")["id"] == "kokoro"
    assert models.recommend("llm")["id"] == "qwen_free"
    est = models.estimate(15, minutes=3.0)
    assert est["within_target"] is True
    assert est["total_low"] <= 0.75
    # pixverse is the priciest video path
    pricey = models.estimate(15, {"video": "pixverse"}, minutes=3.0)
    assert pricey["total_low"] > est["total_low"]


def test_modal_free_credit_covers_gpu():
    est = models.estimate(15, minutes=3.0)
    # Modal Starter $30/mo absorbs the GPU lines; only non-Modal (fal images) is out-of-pocket.
    assert est["modal_gpu_low"] <= est["modal_free_monthly"]
    assert est["out_of_pocket_low"] == round(est["total_low"] - est["modal_gpu_low"], 2)
    assert est["films_per_month_on_free_credit"] >= 10
    assert est["modal_free_monthly"] == 30.0


def test_quality_default_full_motion_and_cheap_split_optin():
    full = models.estimate(45, minutes=10.0)                      # quality default
    cheap = models.estimate(45, minutes=10.0, motion_fraction=0.25)
    assert full["breakdown"]["video"]["qty"] == 120
    assert cheap["breakdown"]["video"]["qty"] == 30
    assert cheap["modal_gpu_low"] < full["modal_gpu_low"]
