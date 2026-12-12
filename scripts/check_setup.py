#!/usr/bin/env python3
"""Smoke test used by lecture 1.4 / 1.5: model reply, data present, Drive folder (Colab), Langfuse trace."""
import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.config import get_settings, DATA
from app import llm

def check(label, fn):
    try:
        r = fn(); print(f"[ OK ] {label}" + (f": {r}" if r else "")); return True
    except Exception as e:
        print(f"[FAIL] {label}: {e}"); return False

def model():
    r = llm.chat([{"role": "user", "content": "Reply with just OK"}], name="setup-check", max_tokens=300)
    if "OK" not in r.text.upper(): raise RuntimeError(f"unexpected reply {r.text!r}")
    return f"model {r.model} replied {r.text.strip()!r}"
def data():
    n = len(list((DATA / "fnol").glob("E-*.txt")))
    if n < 200 or not (DATA / "policies" / "home_policy_wording.md").exists(): raise RuntimeError("data/ incomplete: re-run the clone cell")
    return f"{n} emails, policy wordings present"
def drive():
    base = pathlib.Path("/content/drive/MyDrive/fde-course")
    if not pathlib.Path("/content/drive/MyDrive").exists():
        return "not in Colab or Drive not mounted (ok on a laptop)"
    base.mkdir(parents=True, exist_ok=True); (base / "chroma").mkdir(exist_ok=True); return str(base)
def langfuse():
    s = get_settings()
    if not s.langfuse_public_key: return "skipped (no keys yet; set up in lecture 1.5)"
    from langfuse import get_client
    os.environ.setdefault("LANGFUSE_PUBLIC_KEY", s.langfuse_public_key); os.environ.setdefault("LANGFUSE_SECRET_KEY", s.langfuse_secret_key); os.environ.setdefault("LANGFUSE_HOST", s.langfuse_host)
    c = get_client()
    if not c.auth_check(): raise RuntimeError("auth failed: check keys and LANGFUSE_HOST region")
    llm.flush(); return "authenticated; look for the setup-check trace"

if __name__ == "__main__":
    ok = [check("Model call", model), check("Course data", data), check("Drive folder", drive), check("Langfuse", langfuse)]
    sys.exit(0 if all(ok) else 1)
