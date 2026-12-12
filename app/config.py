"""All settings come from environment variables (or Colab Secrets). One place, no surprises."""
import os, pathlib
from functools import lru_cache
from pydantic import BaseModel

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# One line to switch free models. Free models get retired, so check the README list if you see "model not found".
DEFAULT_MODEL = "gemini-3.5-flash-lite"

def _secret(name, default=""):
    """Env var first, then Colab Secrets if we're in Colab."""
    v = os.environ.get(name)
    if v: return v
    try:
        from google.colab import userdata  # type: ignore
        return userdata.get(name) or default
    except Exception:
        return default

class Settings(BaseModel):
    llm_provider: str = "custom"
    openrouter_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"        # for llm_provider="custom": any OpenAI-compatible endpoint (Gemini, Groq, Together, a local server...)
    llm_api_key: str = ""
    model: str = DEFAULT_MODEL
    fallback_models: list[str] = []
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    chroma_path: str = str(ROOT / "chroma_db")
    policy_api_url: str = "http://localhost:7860/mock/policy"
    claims_api_url: str = "http://localhost:7860/mock/claims"
    escalation_amount: int = 25000

@lru_cache
def get_settings() -> Settings:
    fb = _secret("FALLBACK_MODELS")
    return Settings(
        llm_provider=_secret("LLM_PROVIDER", "custom"),
        openrouter_api_key=_secret("OPENROUTER_API_KEY"),
        llm_base_url=_secret("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"),
        llm_api_key=_secret("LLM_API_KEY"),
        model=_secret("MODEL", DEFAULT_MODEL),
        fallback_models=[m.strip() for m in fb.split(",") if m.strip()],
        langfuse_public_key=_secret("LANGFUSE_PUBLIC_KEY"),
        langfuse_secret_key=_secret("LANGFUSE_SECRET_KEY"),
        langfuse_host=_secret("LANGFUSE_HOST", "https://cloud.langfuse.com"),
        chroma_path=_secret("CHROMA_PATH", str(ROOT / "chroma_db")),
        policy_api_url=_secret("POLICY_API_URL", "http://localhost:7860/mock/policy"),
        claims_api_url=_secret("CLAIMS_API_URL", "http://localhost:7860/mock/claims"),
        escalation_amount=int(_secret("ESCALATION_AMOUNT", "25000")),
    )

# Course notebooks import MODEL directly (slide 1.4): `from config import MODEL`
MODEL = get_settings().model


# ---- Failing-first switch for the labs (Sections 8 and 9) ----
# APP_WEAK=prompts,retrieval,rules,guardrails  (or "all") turns the fixes OFF so the evals fail first; remove the part to switch it back on.
#   prompts    -> the naive first-draft prompts (v0) instead of the tuned ones
#   retrieval  -> plain top-k search over everything; no always-checked core coverages and exclusions
#   rules      -> only the obvious escalation rules (injury, amount); the rest is left to the model
#   guardrails -> no input check, no sender or multi-policy checks, no scrubbing of other customers' details
def weak(part: str) -> bool:
    v = {p.strip() for p in _secret("APP_WEAK").split(",") if p.strip()}
    return "all" in v or part in v
