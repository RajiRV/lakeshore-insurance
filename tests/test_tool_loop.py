"""The tool loop must send each tool call back exactly as received. Gemini 3 attaches a thought signature (extra_content)
to every tool call and answers HTTP 400 on the next request if it is missing."""
import json
from app import llm, tools
from app.adapters import InMemoryPolicySystem

POLICY = {"policy_number": "LM-AUTO-000103", "product": "AUTO", "status": "lapsed", "holder_name": "Sofia Alvarez"}

def test_tool_loop_echoes_extra_content_and_returns_tool_results(monkeypatch):
    seen = []
    def fake_chat(messages, **kw):
        seen.append([dict(m) for m in messages])
        if len(seen) == 1:
            return llm.LLMResult("", "fake", [{"id": "c1", "name": "lookup_policy", "arguments": {"policy_number": "LM-AUTO-000103"},
                                              "extra_content": {"google": {"thought_signature": "SIG"}}}])
        return llm.LLMResult("it is lapsed", "fake")
    monkeypatch.setattr(llm, "chat", fake_chat)
    text, log = tools.run_tool_loop([{"role": "user", "content": "claim"}], tools.make_dispatcher(InMemoryPolicySystem([POLICY])))
    assert text == "it is lapsed" and log[0]["result"]["status"] == "lapsed"
    sent = seen[1]
    assistant = next(m for m in sent if m["role"] == "assistant")
    assert assistant["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "SIG"}}
    assert json.loads(next(m for m in sent if m["role"] == "tool")["content"])["holder_name"] == "Sofia Alvarez"

def test_tool_call_message_without_extra_content():
    r = llm.LLMResult("", "fake", [{"id": "c1", "name": "get_limits", "arguments": {"policy_number": "X"}}])
    assert "extra_content" not in llm.tool_call_message(r)["tool_calls"][0]
