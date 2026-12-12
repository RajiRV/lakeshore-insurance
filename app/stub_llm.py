"""Offline fake model (LLM_PROVIDER=stub). Lets CI, unit tests and notebook execution tests run with no network or key.
It returns canned, valid-shaped output; it is NOT a quality baseline."""
import json, re
from .llm import LLMResult

def stub_chat(messages, *, name="llm-call", tools=None, json_mode=False):
    user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    if "reply with just ok" in user.lower():
        return LLMResult("OK", "stub")
    if json_mode or "json" in " ".join(m["content"] for m in messages if m["role"] == "system").lower():
        pol = re.search(r"LM-(?:AUTO|HOME)-\d{6}", user)
        return LLMResult(json.dumps({"date_of_loss": None, "location": None, "damage_type": "other",
            "policy_number": pol.group(0) if pol else None, "summary": "stub", "missing_fields": ["date_of_loss", "location"]}), "stub")
    return LLMResult("stub reply", "stub")
