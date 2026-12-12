"""The single LLM client. Every model call in the course goes through here so it is traced in Langfuse
and so retries, model fallback and free-tier hints live in one place."""
from __future__ import annotations
import json, os, re, time, random
from dataclasses import dataclass, field
from typing import Any
from .config import get_settings

OPENROUTER_URL = "https://openrouter.ai/api/v1"
OLLAMA_URL = "http://localhost:11434/v1"

class LLMError(Exception): pass
class ModelUnavailable(LLMError): pass
class RateLimited(LLMError): pass

@dataclass
class LLMResult:
    text: str
    model: str
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    raw: Any = None

def _client():
    s = get_settings()
    if s.langfuse_public_key and s.langfuse_secret_key:
        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", s.langfuse_public_key)
        os.environ.setdefault("LANGFUSE_SECRET_KEY", s.langfuse_secret_key)
        os.environ.setdefault("LANGFUSE_HOST", s.langfuse_host)
        from langfuse.openai import OpenAI   # drop-in: same code, every call traced
    else:
        from openai import OpenAI
    if s.llm_provider == "ollama":
        return OpenAI(base_url=OLLAMA_URL, api_key="ollama")
    if s.llm_provider == "custom":
        return OpenAI(base_url=s.llm_base_url, api_key=s.llm_api_key)
    return OpenAI(base_url=OPENROUTER_URL, api_key=s.openrouter_api_key)

HINTS = {
 429: "Rate limit (429): wait a minute, or add another model to FALLBACK_MODELS.",
 "daily": "Daily free-request limit reached. Wait for the reset, switch to another model in MODEL/FALLBACK_MODELS, or change provider (LLM_PROVIDER).",
 404: "Model not found: free models get retired. Pick a current one from the README list and set MODEL.",
 401: "Unauthorized: check LLM_API_KEY in Colab Secrets and that notebook access is on.",
}

_last_call = 0.0
def _pace():
    """Optional spacing between calls (LLM_MIN_INTERVAL seconds) so batch runs stay under free-tier per-minute limits."""
    global _last_call
    gap = float(os.getenv("LLM_MIN_INTERVAL", "0") or 0)
    if gap > 0:
        wait = _last_call + gap - time.monotonic()
        if wait > 0: time.sleep(wait)
    _last_call = time.monotonic()

def _body(e) -> str:
    """Text of the error response. Google returns its error as a JSON array, which the SDK can't parse into the message."""
    r = getattr(e, "response", None)
    try: return (getattr(r, "text", "") or "") + " " + str(e)
    except Exception: return str(e)

def _daily_quota(e) -> bool:
    b = _body(e).lower()
    return "free-models-per-day" in b or "per day" in b or "requests per day" in b or "perday" in b

def _status(e):
    return getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)

def chat(messages: list[dict], *, name: str = "llm-call", tools: list[dict] | None = None,
         json_mode: bool = False, temperature: float = 0.0, max_tokens: int = 1024,
         model: str | None = None, retries: int = 3, metadata: dict | None = None) -> LLMResult:
    s = get_settings()
    if s.llm_provider == "stub":
        from .stub_llm import stub_chat
        return stub_chat(messages, name=name, tools=tools, json_mode=json_mode)
    models = [model or s.model] + [m for m in s.fallback_models if m != (model or s.model)]
    client = _client(); last = None
    for mi, m in enumerate(models):
        has_next = mi < len(models) - 1
        for attempt in range(1 if has_next else retries):   # with a fallback available, don't wait: switch models
            try:
                kw: dict = dict(model=m, messages=messages, temperature=temperature, max_tokens=max_tokens)
                if tools: kw["tools"] = tools
                if json_mode: kw["response_format"] = {"type": "json_object"}
                if s.langfuse_public_key: kw.update(name=name, metadata=metadata or {})
                _pace()
                r = client.chat.completions.create(**kw)
                msg = r.choices[0].message
                tcs = [{"id": t.id, "name": t.function.name, "arguments": json.loads(t.function.arguments or "{}"),
                        **({"extra_content": ec} if (ec := (getattr(t, "model_extra", None) or {}).get("extra_content")) else {})}
                       for t in (msg.tool_calls or [])]
                u = getattr(r, "usage", None)
                return LLMResult(msg.content or "", m, tcs, u.model_dump() if u else {}, r)
            except Exception as e:
                last = e; code = _status(e)
                if code in (404, 400) and json_mode and "response_format" in str(e).lower():
                    json_mode = False; continue          # model has no native JSON mode: fall back to prompt-only
                if code == 404: break                    # next model
                if code == 401: raise LLMError(HINTS[401]) from e
                if code == 429 and _daily_quota(e):
                    if has_next: break                                 # this model's daily quota is used up; the next model has its own
                    raise RateLimited(HINTS["daily"]) from e           # retrying cannot help until the daily reset
                if code == 429 or (code and code >= 500) or code is None:
                    time.sleep(min(2 ** attempt + random.random(), 20)); continue
                raise LLMError(f"{e}") from e
        # this model is exhausted -> try the next one
    code = _status(last)
    raise (RateLimited if code == 429 else ModelUnavailable)(HINTS.get(code, str(last)))

def tool_call_message(r: "LLMResult") -> dict:
    """The assistant message to append to the conversation after the model asked for tools.
    Gemini 3 models attach a 'thought signature' to each tool call and reject the next request if it is not sent back (HTTP 400),
    so extra_content is carried through unchanged."""
    return {"role": "assistant", "content": r.text or None, "tool_calls": [
        {"id": tc["id"], "type": "function", "function": {"name": tc["name"], "arguments": json.dumps(tc["arguments"])},
         **({"extra_content": tc["extra_content"]} if tc.get("extra_content") else {})} for tc in r.tool_calls]}

_JSON_RE = re.compile(r"\{.*\}", re.S)
def parse_json(text: str) -> dict:
    """Parse JSON from a model reply, tolerating ```json fences and chatter around the object."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    try: return json.loads(t)
    except json.JSONDecodeError:
        m = _JSON_RE.search(t)
        if not m: raise
        return json.loads(m.group(0))

def flush():
    """Send any buffered traces (call at the end of scripts and notebooks)."""
    try:
        from langfuse import get_client
        get_client().flush()
    except Exception:
        pass
