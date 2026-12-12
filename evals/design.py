"""Section 5 helpers: the three lanes for actions (5.2) and a checker for the design decision record (5.5).
Deliberately simple, deterministic and offline. They test that your work is complete and consistent,
not that it is wise: the model answer and a human reader do that."""
from __future__ import annotations
import re

LEVELS = ["prompt", "chain", "rag", "tools", "agent"]
LEVEL_WORDS = {"prompt": r"single prompt|one prompt|\bprompt\b", "chain": r"\bchain\b|fixed steps", "rag": r"\brag\b|retriev", "tools": r"\btools?\b|tool calling", "agent": r"\bagents?\b"}

# 5.2: who does what. "assistant" = does it alone, "approve" = assistant prepares and a named person approves, "person" = a person only.
LANES = {
    "Read the email and pull out the date, place and type of loss": "assistant",
    "Look up the policy record": "assistant",
    "Find the clause that applies to the loss": "assistant",
    "Send a claim that mentions a lawyer to an adjuster": "assistant",
    "Draft the acknowledgment letter": "approve",
    "Create the claim in the claims system": "approve",
    "Decide the claim is covered and pay it": "person",
    "Deny a claim": "person",
}
LANE_WHY = {
    "Read the email and pull out the date, place and type of loss": "Low risk and easy to check: a wrong date is visible and fixable.",
    "Look up the policy record": "Read-only. The assistant never changes the policy system.",
    "Find the clause that applies to the loss": "It only suggests, with a citation an adjuster can check.",
    "Send a claim that mentions a lawyer to an adjuster": "Escalating is the safe direction, and the rule is code, not a request in a prompt.",
    "Draft the acknowledgment letter": "The assistant drafts; a named adjuster approves before anything is sent.",
    "Create the claim in the claims system": "It changes a record of truth, so the assistant prepares it and a named adjuster approves (the gate in app/pipeline.py).",
    "Decide the claim is covered and pay it": "A decision with money and legal duties attached. A person's responsibility.",
    "Deny a claim": "Same: a person decides, and the customer is owed an explanation from a person.",
}

def check_lanes(choice: dict[str, str]) -> dict:
    """choice maps each action to 'assistant', 'approve' or 'person'. Returns {action: (ok, why)} and an overall pass flag."""
    out = {a: (choice.get(a) == lane, LANE_WHY[a]) for a, lane in LANES.items()}
    return {"actions": out, "passed": all(ok for ok, _ in out.values())}

RECORD_SECTIONS = {"decision": "decision", "context": "context", "options": "options considered", "why": "why this one",
                   "not": "what it will not do", "revisit": "risks and when we revisit"}

def _sections(md: str) -> dict[str, str]:
    heads = re.findall(r"^##\s*(?:\d+\.\s*)?(.+)$", md, re.M)
    parts = re.split(r"^##\s*(?:\d+\.\s*)?.+$", md, flags=re.M)[1:]
    return {h.strip().lower(): re.sub(r"\*[^*\n]*\*", "", b).strip() for h, b in zip(heads, parts)}   # italic prompt lines are dropped

def levels_named(text: str) -> list[str]:
    return [lv for lv in LEVELS if re.search(LEVEL_WORDS[lv], text, re.I)]

def check_decision_record(md: str) -> list[str]:
    """Return problems with a design decision record. An empty list means it passes the checks."""
    issues: list[str] = []
    secs = _sections(md)
    def sec(key):
        for h, b in secs.items():
            if key in h: return b
        return None
    for k, label in RECORD_SECTIONS.items():
        body = sec(label if k != "not" else "not do")
        if body is None: issues.append(f"missing section: {label}")
        elif len(body.split()) < 5: issues.append(f"section '{label}' is empty or too short")
    dec = sec("decision") or ""
    if not levels_named(dec): issues.append("decision should name the level of the ladder you chose (prompt, chain, RAG, tools or agent)")
    opts = sec("options") or ""
    bullets = [l for l in opts.splitlines() if l.strip().startswith(("-", "*", "•"))]
    if len(bullets) < 3: issues.append("options considered should list at least three options, one per line")
    if len(levels_named(opts)) < 3: issues.append("options should compare at least three different levels of the ladder")
    if not re.search(r"first contact|24 hours|45 minutes|handling time|success metric|metric", sec("why") or "", re.I):
        issues.append("'why this one' should tie the choice to the success metric from your scope")
    nots = sec("not do") or ""
    if not re.search(r"approv|adjuster|person|human", nots, re.I): issues.append("'what it will not do' should say a person approves before anything is created or sent")
    if not re.search(r"decid|settl|deny|denial|pay|payment|approve (the )?claim", nots, re.I): issues.append("'what it will not do' should say who decides, settles or pays claims")
    rev = sec("revisit") or ""
    if not re.search(r"\d", rev) or not re.search(r"\bif\b|\bwhen\b|\bonce\b|revisit|review", rev, re.I):
        issues.append("risks should name a measurable trigger (a number) for when you would revisit the choice")
    words = len(re.sub(r"\*[^*\n]*\*", "", md).split())
    if words > 400: issues.append(f"too long for a short record: {words} words (keep it under 400)")
    return issues
