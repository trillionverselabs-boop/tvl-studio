"""Model catalogue + cost estimator — the setup picker in TVL Studio.

Every entry is grounded in the pricing we verified in session 20261119_171807
(PixVerse ~$0.25/clip; Modal GPU open image-to-video at cents; Krea image
~$0.03–0.07; MuseTalk ~$0.20 per 3-min film; HyperFrames/Kokoro/ffmpeg $0).
Prices are `estimated`/`curated` — the GPU experiment would measure the real
speed/cost. Nothing here is a quote.

The goal: high quality at the lowest cost — a 3-minute film at $0.50–0.75
(images + moving video), scaling to 10 minutes. `recommend` picks the cheapest
model that supports a task; `estimate` prices a project BEFORE it starts.
"""
from __future__ import annotations

# id, name, kind, unit, price_low, price_high, license, source, note
CATALOGUE = [
    # kind=image — fal FLUX is the cheap path (config image_gen = fal-ai/flux-2/klein/9b)
    {"id": "flux_schnell", "name": "FLUX.1 schnell (fal)", "kind": "image", "unit": "image",
     "price_low": 0.003, "price_high": 0.003, "license": "commercial ok",
     "source": "portal", "note": "cheapest; drafts/batches"},
    {"id": "flux2_flash", "name": "FLUX.2 flash (fal)", "kind": "image", "unit": "image",
     "price_low": 0.005, "price_high": 0.005, "license": "commercial ok",
     "source": "portal", "note": "fast, cheap"},
    {"id": "flux2_klein", "name": "FLUX.2 klein 9B (fal)", "kind": "image", "unit": "image",
     "price_low": 0.009, "price_high": 0.014, "license": "commercial ok",
     "source": "portal", "note": "configured default; edit + references for character consistency"},
    {"id": "flux2_dev", "name": "FLUX.2 dev (fal)", "kind": "image", "unit": "image",
     "price_low": 0.012, "price_high": 0.025, "license": "commercial ok",
     "source": "portal", "note": "higher quality"},
    {"id": "krea", "name": "Krea image (Portal)", "kind": "image", "unit": "image",
     "price_low": 0.03, "price_high": 0.07, "license": "check Krea terms",
     "source": "portal", "note": "pricier; keep as an option"},
    {"id": "hyperframes_gfx", "name": "HyperFrames graphics (local)", "kind": "image",
     "unit": "image", "price_low": 0.0, "price_high": 0.0, "license": "$0 local",
     "source": "local", "note": "titles/graphics only, not characters"},
    # kind=video
    {"id": "ltx", "name": "LTX-Video (Modal GPU)", "kind": "video", "unit": "5s clip",
     "price_low": 0.01, "price_high": 0.03, "license": "open weights",
     "source": "modal", "free_credit": True, "note": "fastest; cheapest motion"},
    {"id": "cogvideox", "name": "CogVideoX (Modal GPU)", "kind": "video", "unit": "5s clip",
     "price_low": 0.04, "price_high": 0.08, "license": "Apache-2.0",
     "source": "modal", "free_credit": True, "note": "commercial-safe"},
    {"id": "wan22", "name": "Wan 2.2 (Modal GPU)", "kind": "video", "unit": "5s clip",
     "price_low": 0.04, "price_high": 0.13, "license": "Apache-2.0",
     "source": "modal", "free_credit": True, "note": "SOTA-open, heavier"},
    {"id": "pixverse", "name": "PixVerse (Portal)", "kind": "video", "unit": "5s clip",
     "price_low": 0.25, "price_high": 0.25, "license": "check PixVerse terms",
     "source": "portal", "note": "current no-GPU path; priciest"},
    # kind=voice
    {"id": "kokoro", "name": "Kokoro TTS (local)", "kind": "voice", "unit": "film",
     "price_low": 0.0, "price_high": 0.0, "license": "$0 local",
     "source": "local", "note": "VO + dialogue, offline"},
    {"id": "musetalk", "name": "MuseTalk lip-sync (Modal A100)", "kind": "lipsync",
     "unit": "film", "price_low": 0.20, "price_high": 0.20, "license": "MIT",
     "source": "modal", "free_credit": True, "note": "optional; ~$0.20 per 3-min film"},
    # kind=render
    {"id": "hyperframes", "name": "HyperFrames render + ffmpeg (local)", "kind": "render",
     "unit": "film", "price_low": 0.0, "price_high": 0.0, "license": "$0 local",
     "source": "local", "note": "assembly + loudness finish"},
    # kind=llm (text generation: script ideas, intents, titles)
    {"id": "qwen_free", "name": "Qwen 4 Max (free, Portal)", "kind": "llm", "unit": "call",
     "price_low": 0.0, "price_high": 0.0, "license": "$0 free",
     "source": "portal", "note": "default text model — qwen/qwen4-max:free"},
]

BY_ID = {m["id"]: m for m in CATALOGUE}
DEFAULTS = {"image": "flux2_klein", "video": "ltx", "voice": "kokoro", "lipsync": "musetalk",
            "render": "hyperframes", "llm": "qwen_free"}
TARGET_3MIN = (0.50, 0.75)   # USD, images + moving video
MODAL_FREE_MONTHLY = 30.0    # Modal Starter: $30/mo free compute (Functions/Sandboxes), per-second


def recommend(kind: str) -> dict:
    """Cheapest model that supports a task (local/free first, then price)."""
    cands = [m for m in CATALOGUE if m["kind"] == kind]
    if not cands:
        raise ValueError(f"no model for kind {kind!r}")
    free = [m for m in cands if m["price_high"] == 0]
    return (min(free, key=lambda m: m["price_high"]) if free
            else min(cands, key=lambda m: m["price_high"]))


def estimate(shots: int, choices: dict | None = None, minutes: float = 3.0,
             lipsync: bool = False, image_reuse: float = 0.5,
             motion_fraction: float = 1.0) -> dict:
    """Price a project before it starts. `image_reuse` = fraction of shots that
    reuse an existing image (0..1). `motion_fraction` = fraction of 5s slots that
    get a GENERATED clip (1.0 = full motion, the quality default; lower = more
    HyperFrames push-ins on stills, cheaper but may look static — opt-in only).
    Returns a per-task breakdown + total."""
    ch = {**DEFAULTS, **(choices or {})}
    n = max(1, int(shots))
    new_images = max(1, round(n * (1 - image_reuse)))
    clips = max(1, round(minutes * 60 / 5 * motion_fraction))   # generated 5s clips
    out = {}
    for kind, key in (("image", "image"), ("video", "video"), ("voice", "voice"),
                      ("lipsync", "lipsalk"), ("render", "render")):
        mid = ch.get(key)
        if mid is None:
            continue
        m = BY_ID[mid]
        if kind == "image":
            qty = new_images
        elif kind == "video":
            qty = clips
        else:
            qty = 0 if (kind == "lipsync" and not lipsync) else 1
        if qty == 0:
            continue
        lo, hi = m["price_low"] * qty, m["price_high"] * qty
        out[kind] = {"model": m["name"], "qty": qty, "unit": m["unit"],
                     "low": round(lo, 2), "high": round(hi, 2)}
    total_lo = round(sum(v["low"] for v in out.values()), 2)
    total_hi = round(sum(v["high"] for v in out.values()), 2)
    modal_lo = round(sum(v["low"] for k, v in out.items() if BY_ID[ch[k]]["source"] == "modal"), 2)
    modal_hi = round(sum(v["high"] for k, v in out.items() if BY_ID[ch[k]]["source"] == "modal"), 2)
    # Modal Starter $30/mo free compute absorbs the GPU lines; only the excess is out-of-pocket.
    oop_lo = round(max(0.0, modal_lo - MODAL_FREE_MONTHLY) + (total_lo - modal_lo), 2)
    oop_hi = round(max(0.0, modal_hi - MODAL_FREE_MONTHLY) + (total_hi - modal_hi), 2)
    films = int(MODAL_FREE_MONTHLY // modal_hi) if modal_hi > 0 else None
    return {"shots": n, "minutes": minutes, "choices": {k: BY_ID[v]["name"] for k, v in ch.items()},
            "breakdown": out, "total_low": total_lo, "total_high": total_hi,
            "modal_gpu_low": modal_lo, "modal_gpu_high": modal_hi,
            "modal_free_monthly": MODAL_FREE_MONTHLY,
            "out_of_pocket_low": oop_lo, "out_of_pocket_high": oop_hi,
            "films_per_month_on_free_credit": films,
            "target_3min": TARGET_3MIN,
            "within_target": total_lo <= TARGET_3MIN[1],
            "note": "quality default = full generated motion; cheap still-push-in split is opt-in (motion_fraction<1). Spend order: Modal $30/mo free credit first (rolls over on the 1st), then Nous Portal sparingly — real monthly allowance is $0.",
            "provenance": "estimated — model prices, not a measurement"}


def catalogue() -> list[dict]:
    return [dict(m) for m in CATALOGUE]
