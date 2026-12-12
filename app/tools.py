"""Tools the LLM may call. Deliberately read-only: there is NO tool that approves, pays or creates a claim (least privilege)."""
from __future__ import annotations
import json
from . import llm
from .adapters import PolicySystem, SystemError_, NotFound

TOOL_DEFS = [
 {"type": "function", "function": {"name": "lookup_policy", "description": "Look up a Lakeshore policy record (status, product, holder, period, endorsements).",
   "parameters": {"type": "object", "properties": {"policy_number": {"type": "string", "description": "e.g. LM-AUTO-000101"}}, "required": ["policy_number"]}}},
 {"type": "function", "function": {"name": "get_limits", "description": "Get the coverage limits for a policy.",
   "parameters": {"type": "object", "properties": {"policy_number": {"type": "string"}}, "required": ["policy_number"]}}},
 {"type": "function", "function": {"name": "get_deductible", "description": "Get the deductible(s) for a policy.",
   "parameters": {"type": "object", "properties": {"policy_number": {"type": "string"}}, "required": ["policy_number"]}}},
]

def make_dispatcher(policy_system: PolicySystem, allowed_policy: str | None = None):
    """Returns call(name, args) -> JSON string. Errors come back as JSON so the model can react, never as crashes.
    allowed_policy: if set, tools only work for the claim's own policy (stops a prompt-injected lookup of someone else's)."""
    table = {"lookup_policy": policy_system.get_policy, "get_limits": policy_system.get_limits, "get_deductible": policy_system.get_deductible}
    def call(name: str, args: dict) -> str:
        if name not in table: return json.dumps({"error": f"unknown tool {name}"})
        pn = (args or {}).get("policy_number", "")
        if allowed_policy and pn != allowed_policy: return json.dumps({"error": "not permitted: you may only look up the policy for this claim"})
        try: return json.dumps(table[name](pn))
        except NotFound: return json.dumps({"error": f"policy {pn} not found"})
        except SystemError_ as e: return json.dumps({"error": f"system unavailable: {e}"})
    return call

def run_tool_loop(messages: list[dict], dispatcher, max_steps: int = 4, name: str = "tool-loop") -> tuple[str, list[dict]]:
    """Plain tool-calling loop (lecture 7.1): call model, run requested tools, feed results back, stop when it answers."""
    log = []
    for step in range(max_steps):
        r = llm.chat(messages, name=f"{name}-{step}", tools=TOOL_DEFS, max_tokens=1500)
        if not r.tool_calls: return r.text, log
        messages.append({"role": "assistant", "content": r.text or None, "tool_calls": [
            {"id": tc["id"], "type": "function", "function": {"name": tc["name"], "arguments": json.dumps(tc["arguments"])}} for tc in r.tool_calls]})
        for tc in r.tool_calls:
            out = dispatcher(tc["name"], tc["arguments"]); log.append({"tool": tc["name"], "args": tc["arguments"], "result": json.loads(out)})
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": out})
    return "I could not finish within the step limit.", log
