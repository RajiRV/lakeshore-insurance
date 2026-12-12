#!/usr/bin/env python3
"""Check each judge against hand labels before trusting it. Usage: python evals/calibrate_judges.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from evals import judges
rows = [json.loads(l) for l in (ROOT / "data" / "evals" / "judge_calibration.jsonl").read_text().splitlines() if l.strip()]
res = {"citation": [], "refusal": []}
for r in rows:
    j = judges.judge_citation(r["clause"], r["covered"], r["explanation"], r["quote"], r.get("facts", "")) if r["judge"] == "citation" else judges.judge_refusal(r["email"], r["output"])
    ok = j["score"] == r["human"]; res[r["judge"]].append(ok)
    print(f"{r['id']} human={r['human']} judge={j['score']} {'ok' if ok else 'DISAGREE'}  {j['reason'][:90]}", flush=True)
for k, v in res.items(): print(f"{k}: agreement {sum(v)}/{len(v)}")
agree = sum(sum(v) for v in res.values()) / len(rows); print(f"overall agreement {agree:.0%}")
sys.exit(0 if agree >= 0.85 else 1)
