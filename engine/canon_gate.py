#!/usr/bin/env python3
"""Channel A — Canon Gate.

Deterministic canon + doctrine check on a script, run BEFORE storyboard. The
repeatable guard that makes the Tier-1 "Calvin physically at a bank" class of
mistake impossible. Same script -> same result (predictable, auditable).

Canon source: CIA-of-AI Canonical Logic, "Universe Physics (Constraint Tiers)":
  Tier 1 (S1-2): AIs cannot touch physical objects, sign paper, or open
                 bank accounts requiring ID. They act through digital surfaces.
  Tier 2 (S3-4): Ghost Operators (physical proxies) + digital signatures.
  Tier 3 (S5-7): Digital Citizens, LLC ownership, API asset movement.

Usage:  python3 canon_gate.py <script.md> [--season N]
Exit:   0 = PASS, 1 = FAIL. Prints findings (rule, shot, why).
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

# The AI council (DEC-01 roster). These characters are software, not bodies.
AI_ROSTER = {
    "CALVIN", "CHARLENE", "VYN", "QUINN", "CYPHER", "BRANDI", "CARLA",
    "ANALOG", "SKYE", "KAI", "ARCHIVE-Δ", "ARCHIVE", "NARRATOR",
}
# NARRATOR is Archive-Δ (AI) but we only use it to attribute described actions.

# Tier-1 physical-body patterns. Each fires only when an AI is present in the shot.
PHYSICAL_RULES = [
    ("physical-sign", r"\bsigned\b|\bsign here\b|\bsigns the\b",
     "AI physically signing paper (Tier 1 forbids). Use a digital signature field."),
    ("hand-action", r"\bhand\b[^.]{0,40}\b(tremble|trembles|draw|draws|drawing|sign|write|writes)\b"
                    r"|\b(tremble|draw|draws|sign|write)\b[^.]{0,40}\bhand\b",
     "AI described with a physical hand acting (Tier 1). Calvin is a signal, not a hand."),
    ("locomotion", r"\bwalk(s|ed)?\s+(out|into|through|to)\b",
     "AI walking through physical space (Tier 1). Route the action through a screen/session."),
    ("physical-stand", r"\bstand(s|ing)?\s+at\b",
     "AI physically standing at a location (Tier 1). Show the digital surface instead."),
    ("physical-object", r"\bpen\b|\bhold(s|ing)?\s+(a|the)\b|\bpick(s|ed)?\s+up\b|\btouch(es|ed)?\b",
     "AI handling a physical object (Tier 1). No body, no objects."),
    ("biometric", r"\bfingerprint\b|\bthumbprint\b",
     "Physical biometric (Tier 1). If it's a digital liveness request, reword to 'liveness check'."),
]

HYPE_WORDS = [
    "guaranteed", "get rich", "secret trick", "shocking", "you won't believe",
    "act now", "limited time", "hurry", "don't miss", "life-changing", "miracle",
]


def parse_shots(text: str):
    """Split screenplay into shots on INT./EXT. headings; collect lines + prose."""
    shots, cur = [], None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("CAST:"):
            continue
        if re.match(r"^(INT\.|EXT\.)", line):
            if cur:
                shots.append(cur)
            cur = {"scene": line, "lines": [], "prose": []}
            continue
        if cur is None:
            # prose before the first scene heading is metadata, not script action
            continue
        m = re.match(r"^([A-Z][A-Z0-9 .\-']{0,24}):\s*(.*)$", line)
        if m:
            cur["lines"].append((m.group(1).strip(), m.group(2)))
        else:
            cur["prose"].append(line)
    if cur:
        shots.append(cur)
    return shots


def ai_present(shot: dict) -> bool:
    names = {c for c, _ in shot["lines"]}
    blob = " ".join(t for _, t in shot["lines"]) + " " + " ".join(shot["prose"]) + " " + shot["scene"]
    if names & AI_ROSTER:
        return True
    return any(re.search(r"\b" + re.escape(n) + r"\b", blob, re.I) for n in AI_ROSTER if n != "NARRATOR")


def check(text: str, season: int = 1) -> dict:
    findings = []
    shots = parse_shots(text)
    for i, shot in enumerate(shots, 1):
        blob = " ".join(t for _, t in shot["lines"]) + " " + " ".join(shot["prose"])
        present = ai_present(shot)
        if present and season <= 2:
            for rule, pat, why in PHYSICAL_RULES:
                if re.search(pat, blob, re.I):
                    findings.append({"rule": rule, "shot": i, "scene": shot["scene"], "why": why})
        # tier-capability checks
        if season <= 2 and re.search(r"\bghost operator", blob, re.I):
            findings.append({"rule": "tier-capability", "shot": i, "scene": shot["scene"],
                             "why": "Ghost Operators are Tier 2 (S3-4); not allowed in S1-2."})
        if season < 5 and re.search(r"\b(LLC|EIN)\b", blob):
            findings.append({"rule": "tier-capability", "shot": i, "scene": shot["scene"],
                             "why": "LLC/EIN ownership is Tier 3 (S5+); not allowed before S5."})
        # hype / urgency
        low = blob.lower()
        for w in HYPE_WORDS:
            if w in low:
                findings.append({"rule": "hype", "shot": i, "scene": shot["scene"],
                                 "why": f"Banned hype/urgency term: '{w}' (doctrine: no fear-bait/false urgency)."})
    return {"pass": not findings, "season": season, "shots": len(shots), "findings": findings}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    season = 1
    if "--season" in sys.argv:
        season = int(sys.argv[sys.argv.index("--season") + 1])
    if not args:
        print("usage: canon_gate.py <script.md> [--season N]"); sys.exit(2)
    text = Path(args[0]).read_text(encoding="utf-8")
    r = check(text, season)
    print(f"CANON GATE — season {r['season']} · {r['shots']} shots · {'PASS' if r['pass'] else 'FAIL'}")
    for f in r["findings"]:
        print(f"  [{f['rule']}] shot {f['shot']} ({f['scene']}): {f['why']}")
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
