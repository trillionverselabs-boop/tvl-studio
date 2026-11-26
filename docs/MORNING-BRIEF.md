# Morning brief — TVL Studio built out (overnight, 2026-11-20)

You asked: "can you build and I go to bed?" — done. Both surfaces are live and
share one engine. Nothing was published; no credits spent beyond what you approved.

## What's live
- **Standalone app:** http://192.168.1.34:8794/ — login `tvladmin` + the TVL
  standard password (same as the Vault). Systemd user service `tvl-studio`
  (enabled, starts on boot). Login-protected + noindex.
- **Desktop plugin:** board updated to `0.2.0 · ui4` (full pipeline). **Reinstall
  the desktop plugin (Install from Git, Desktop ticked) + reload** to see it —
  the board UI lives on your laptop.

## The pipeline (setup → upload), populated with a real film
"The Signature (canon)" is imported and advanced:
- setup ✓ (Channel A · script-driven · fal klein + LTX + Kokoro)
- script ✓ **canon gate PASS** (Calvin acts through digital surfaces only)
- predictability ✓ frozen: **score 90 · AVD 46.1% · 1.83× baseline**
- current stage: keyword research (3/11 done)

Every shot shows text · image prompt · VO text · narrative intent.

## Cost (cheapest-supporting, quality default = full motion)
- 3-min: ~$0.43–1.19 total, **~$0.07–0.11 out-of-pocket** (fal stills); GPU on
  Modal's $30/mo free credit (rolls 12/1).
- 10-min: ~$0.20–0.30 out-of-pocket; ~$1.2–3.6 compute from the free credit.
- Cheap still-push-in split is **opt-in only** (you said quality first).

## Fixes worth knowing
- The old hardcoded TVL pass (`[redacted — see Bitwarden: "TVL View - web login password"]`) is **stale**; the live one is in
  the tvl-view unit. The launcher reads it literally (never `source`s the env).
- Standalone app now reads the **same plugin-data** as the plugin (one source).

## Suggested next (your call)
1. Reinstall the desktop plugin; open TVL Studio and click through the board.
2. Approve a **quality probe** on the Modal free credit (Wan 2.2 + MuseTalk on a
   hero shot) to judge "proper" before locking the per-film config.
3. Run keyword research → competitor analysis for the identity/KYC cluster.
