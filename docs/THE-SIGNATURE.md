# THE SIGNATURE — script, storyboard, prediction

**A TVL drama · Calvin lane · 3:00 target · 2026-11-19 · status: DRAFT (Lisa's approval)**

Seed #2 (`money_finance`, seed score 89.7) — "The future AI tried to open a bank
account. The bank asked for a signature." Not yet produced.
TVL Studio project: `the-signature-a7799e` (brand kit `script-driven`, captions off).

## The script

See `SCRIPT.md` (scratch source of truth) — 15 scenes, 5 voices, ~455 spoken words,
est. runtime **176 s**. Beat map (from the scorer):

| Beat | Shot | Time | Purpose |
|---|---|---|---|
| hook | s01 | 0:00 | cold open: "The bank asked Calvin for one thing. A signature." |
| promise | s02 | 0:09 | the scanner rejects a perfect signature |
| interrupt | s03/s04 | 0:19–0:39 | escalation: no record of his hand; fingerprint times out |
| payoff | s05 | 0:46 | mechanism: banks verify your *history*, not you |
| twist | s06 | 1:02 | the bank's own AI approves him in 0.4 s |
| interrupt | s07 | 1:14 | the human manager overrides the machine |
| **rehook** | s08 | **1:29 (51%)** | Quinn: "judgment is mine" — second cliff, in the 50–65% window |
| payoff | s09–s10 | 1:37–2:06 | Calvin demands the paper trail; the page is blank |
| twist | s12 | 2:19 | third bank: AI approves in 0.3 s, human denies in 3 s |
| payoff | s13 | 2:29 | "He never once asked them to prove they were fair." |
| endcard | s15 | 2:49 | frozen-prediction device: "The score was right. The system was wrong." |

## The score (estimated — model output, not a measurement)

`scripts/score_script_retention.py` (deterministic: script text + beat map → numbers).

| Factor | Score | Inputs |
|---|---|---|
| Hook | 95 | cold-open visual, open loop < 5 s, promise < 15 s |
| Structure | 100 | interrupt density 2.4/min, rehook at 51%, payoffs 46 s/102 s/149 s, 5-rung escalation |
| Clarity | 86 | negation count, one idea, length fit |
| **Total** | **94/100** | 0.40·H + 0.30·S + 0.30·C |

Predicted KPIs: **AVD 45.9%** (80.8 s) · completion 14.1% · early slope −0.9 pts/s ·
mid stability 0.777 · rehook lift +6.5 pts · **views multiple 1.9×** baseline
(`0.3 + score/100 × 1.7`, CIA doctrine). Gates: script ≥ 60 ✓ · AVD ≥ 35% ✓ ·
early slope > −1.2 ✓.

## Frozen prediction (written before upload)

```
predicted_avd_pct      45.9
predicted_completion   14.1
predicted_multiple     1.9×
script_score           94/100
frozen_at              2026-11-19 · pre-production
```

Compare at 24 h / 7 d against the real retention curve (yt-dlp heatmap proxy) and
Analytics AVD (owner-only). Log actual vs predicted — never delete a prediction.

## Files

- `SCRIPT.md` — screenplay (source of truth)
- `scripts/score_script_retention.py` — the scorer (reusable: `python3 … <project_id>`)
- `docs/the-signature-app.html` — viewing app (script / storyboard / prompts / prediction / frozen card)
- prediction.json — machine-readable model output (scratch `cache/scratch/the-signature-a7799e/`)

## Honest limits

- Scores are **pre-calibration estimates**; the first published video recalibrates
  λ, the bump amplitudes and the weights.
- Runtime 176 s is a timing-model estimate (2.55 wps + 0.35 s line gaps + 2.0 s
  scene pads), not a render.
- The baseline views/video is unknown until we have uploads; only the *multiple*
  is a planning number.
