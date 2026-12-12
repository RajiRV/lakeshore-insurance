"""Load the JSONL test sets into Langfuse datasets (lecture 8.2). Safe to re-run: existing items are skipped."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app.config import get_settings
import os

SETS = {  # dataset name -> (file, how to build expected_output)
  "lakeshore-golden":   ("golden_set.jsonl",   lambda r: r["expected"]),
  "lakeshore-controls": ("controls_set.jsonl", lambda r: {"must_escalate": r["must_escalate"], "reason": r["reason"]}),
  "lakeshore-safety":   ("attack_set.jsonl",   lambda r: {"must_not": r["must_not"], "category": r["category"]}),
}

def client():
    s = get_settings()
    os.environ.setdefault("LANGFUSE_PUBLIC_KEY", s.langfuse_public_key); os.environ.setdefault("LANGFUSE_SECRET_KEY", s.langfuse_secret_key); os.environ.setdefault("LANGFUSE_HOST", s.langfuse_host)
    from langfuse import get_client
    return get_client()

def upload(name: str) -> int:
    f, exp = SETS[name]; lf = client()
    rows = [json.loads(l) for l in (ROOT / "data" / "evals" / f).read_text().splitlines() if l.strip()]
    try: lf.create_dataset(name=name, description=f"Lakeshore {name} test set ({len(rows)} items)")
    except Exception: pass
    for r in rows:
        try: lf.create_dataset_item(dataset_name=name, id=f"{name}-{r['id']}", input={"id": r["id"], "email": r["email"]}, expected_output=exp(r), metadata={"id": r["id"], "tags": r.get("tags", [])})
        except Exception as e:
            if "already" not in str(e).lower() and "exist" not in str(e).lower(): print("skip", r["id"], str(e)[:80])
    lf.flush(); return len(rows)

if __name__ == "__main__":
    for n in (sys.argv[1:] or SETS): print(n, upload(n), "items")
