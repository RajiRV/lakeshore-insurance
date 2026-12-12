import os, sys, pathlib
os.environ.setdefault("LLM_PROVIDER", "stub")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
