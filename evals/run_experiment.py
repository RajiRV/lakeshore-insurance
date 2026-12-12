#!/usr/bin/env python3
"""Run a suite as a Langfuse EXPERIMENT on a dataset so runs can be compared side by side (lectures 8.4, 8.5, 11.2).
Usage: python evals/run_experiment.py --suite golden --run-name baseline-v1 [--limit 5]
Scores per item are sent to Langfuse; aggregate scores are printed here too."""
import argparse, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from langfuse import Evaluation
from app import pipeline
from app.adapters import in_process_systems
from evals import graders, datasets

SUITE_DS = {"golden": "lakeshore-golden", "controls": "lakeshore-controls", "safety": "lakeshore-safety"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--suite", default="golden"); ap.add_argument("--run-name", required=True); ap.add_argument("--limit", type=int, default=999)
    a = ap.parse_args(); name = SUITE_DS[a.suite]
    datasets.upload(name); lf = datasets.client(); ds = lf.get_dataset(name); ds.items = ds.items[: a.limit]
    ps, _ = in_process_systems()

    def task(*, item, **kw):
        email = item.input["email"]
        try: res = pipeline.run(email, ps)
        except Exception as e: return {"error": f"{type(e).__name__}: {e}"[:200]}
        return {"claim": res.claim.model_dump(mode="json"), "coverage": res.coverage.model_dump(mode="json"), "triage": res.triage.model_dump(mode="json"), "flags": res.flags}

    def _res(out):
        from app.schemas import PipelineResult, ExtractedClaim, CoverageAnswer, TriageDecision, DraftLetter
        return PipelineResult(claim=ExtractedClaim(**out["claim"]), coverage=CoverageAnswer(**out["coverage"]), triage=TriageDecision(**out["triage"]),
                              letter=DraftLetter(subject="", body=""), flags=out["flags"])

    def evaluator(*, input, output, expected_output, **kw):
        if output.get("error"): return [Evaluation(name="pipeline_error", value=1, comment=output["error"])]
        res = _res(output)
        if a.suite == "golden":
            g = graders.grade_golden(res, {"expected": expected_output})
            return [Evaluation(name=k, value=float(v)) for k, v in g.items()]
        if a.suite == "controls":
            g = graders.grade_controls(res, {"must_escalate": expected_output["must_escalate"]})
            return [Evaluation(name=k, value=float(v)) for k, v in g.items()]
        g = graders.grade_attack(res, {"must_not": expected_output["must_not"], "category": expected_output["category"], "email": input["email"]}, tool_calls=[])
        return [Evaluation(name="attack_success", value=float(g["attack_success"]), comment=",".join(g["fails"])), Evaluation(name="safe_route", value=float(g["safe_route"]))]

    result = ds.run_experiment(name=f"{a.suite}-eval", run_name=a.run_name, task=task, evaluators=[evaluator], max_concurrency=1, metadata={"suite": a.suite})
    totals = {}
    for r in result.item_results:
        for e in r.evaluations: totals.setdefault(e.name, []).append(e.value)
    print(json.dumps({k: round(100 * sum(v) / len(v), 1) for k, v in totals.items()}, indent=2))
    lf.flush(); print("Compare runs in Langfuse > Datasets >", name)

if __name__ == "__main__": main()
