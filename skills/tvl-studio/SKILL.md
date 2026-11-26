---
name: tvl-studio
description: Use when making a film from a script with TVL Studio (storyboard, images, voices, render).
version: 0.1.0
author: Trillionverse Labs
license: MIT
metadata:
  hermes:
    tags: [tvl, video, storyboard, tts, hyperframes]
---

# TVL Studio — the repeatable script-to-film loop

Tools: `studio_import_script`, `studio_list`, `studio_status`,
`studio_attach_image`, `studio_attach_portrait`, `studio_voiceover`,
`studio_assemble`, `studio_brands`. The desktop board lives at **TVL Studio**
in the left nav; its buttons hand the image loop to the focused session.

## The loop (any agent or bot can run it)

1. `studio_import_script(name, script, brand?, style?)` — parses screenplay
   (`INT./EXT.` headings, `CHARACTER: dialogue`, `CAST: NAME — description`),
   markdown scenes, or plain prose. Returns project id + first `next_action`.
2. Read `studio_status(project)` → `next_action`:
   - `generate_portrait` / `generate_image`: call the host's **image_generate**
     with the given `prompt` and `reference_image_urls` (portraits keep
     characters consistent; ≤4 refs). Attach the returned file with
     `studio_attach_portrait` / `studio_attach_image`. Repeat.
   - `voiceover`: call `studio_voiceover(project)` — local Kokoro TTS, one
     voice per character from the brand kit, free. ~10–30 s/shot.
   - `assemble`: call `studio_assemble(project)` — HyperFrames composition,
     check gate, render, ffmpeg loudness finish. 1–5 min.
   - `done`: deliver the film with `MEDIA:<film path>`.
3. Never fabricate an image or audio path — attach only files that exist.

## The Channel Pipeline (0.2.0) — the whole channel, stage by stage

`studio_pipeline(project)` reads the ordered stages; `studio_advance_stage(project,
stage, data)` sets a stage's output, runs its gate, marks done/blocked:

    setup -> keyword_research -> competitor_analysis -> thumbnail_review ->
    script_ideas -> script -> predictability -> thumbnail -> video -> approval -> upload

- **setup**: channel dropdown (Channel A, name TBD) + brand kit + model picker.
  `studio_models` returns the catalogue with prices + cheapest-supporting
  recommendation + a cost estimate BEFORE starting. Target $0.50–0.75 per 3-min
  film. Modal Starter $30/mo free compute covers the GPU (LTX/CogVideoX/Wan/MuseTalk);
  only fal FLUX images are out-of-pocket (~$0.003–0.014/image; default flux-2/klein/9b,
  the configured image_gen model). Free Qwen (qwen/qwen4-max:free) for text.
- **script**: the canon gate (`engine/canon_gate.py`) enforces CIA-of-AI Tier physics
  (Tier 1: AIs act through digital surfaces, never touch/sign/open ID-gated accounts).
  A violating script is blocked before storyboard.
- **script detail**: each line carries `text`, `intent` (a `> …` line after dialogue),
  and each shot carries `vo_text` (narration) + `image_prompt`. The board shows
  text · prompt · VO · intent per shot.
- **predictability**: `engine/predictability.py` freezes the forecast (script score,
  AVD%, completion, rehook lift, views multiple) — the Archive-Δ device.
- **approval / upload**: Lisa's gate; upload carries title/description/tags + URL.

## Standalone server (:8794) — same engine, viewable on the LAN

`server.py` + `public/index.html` serve the same pipeline as a login-protected,
noindex web app (systemd user unit `tvl-studio`, launcher `scripts/run-server.sh`).
It shares the charlene profile's plugin-data (set HERMES_HOME + PYTHONPATH to
~/.hermes/hermes-agent so plugin_storage resolves the same dir as the plugin).

Credential pitfalls (cost real debugging time):
- NEVER `source` the env file — a password with shell-special chars gets
  corrupted. Read literally with `grep -m1 KEY file | cut -d= -f2-`.
- The TVL standard pass lives inline in the tvl-view unit
  (`Environment=TVL_VIEW_PASS=…`); reuse it via `cut -d= -f3-` (skip the
  `Environment=` prefix). Do NOT use `sed s///` — the pass contains `/`.
- Old hardcoded password in verify.py/Academy defaults is STALE and now removed.
  Credentials live in ~/.config/tvl-view/env and ~/.config/tvl-academy/env (mode 600),
  recorded in the Bitwarden vault as "TVL View - web login password" and
  "TVL Academy - web login password".

## Brand kits

`studio_brands(action=list|save|apply)` — one kit brands all four media:
image style-lock (`visual.style_prompt`), video palette/fonts, voices
(`voice.narrator` + `pool`), music (`music.mode: none|file`). Bundled:
`tvl` (TVL look) and `script-driven` (default; visuals follow the script).
The app UI is always TVL-branded regardless of kit.

**Captions:** `studio_import_script(captions=false)` renders clean cinematic
frames — voiceover still plays, no dialogue text on screen (Lisa's preference
for the drama lane, 2026-11-19). Kits can also set `text.captions`.

## Limits (honest, verified 2026-11-19)

- 12 Kokoro voices; characters beyond that share voices. No cloning/lip-sync.
- Images: host image_generate (Portal) — 1K/2K, ≤4 references; credits apply.
- Generated live-action clips are NOT part of this pipeline yet (Portal
  video_generate 1–15 s is a later phase); motion = HyperFrames animation.
- Music: kit file only (inside the data dir); no auto-composed score yet.
- Film length: no hard cap; render time and 30 GB RAM are the real limits.
