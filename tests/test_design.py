import pathlib
from evals.design import LANES, check_lanes, check_decision_record, levels_named

ROOT = pathlib.Path(__file__).parent.parent

GOOD = """# Design decision record
## 1. Decision
Build the first release as a fixed chain with retrieval (RAG): extract the facts, look up the policy in code, retrieve clauses, answer with a citation, route by rules in code, draft a letter.
## 2. Context
First contact takes up to 3 days at busy times and each claim takes about 45 minutes. Customer data must stay in approved systems.
## 3. Options considered
- Single prompt: quick, but no citations and it cannot see the policy status.
- Chain with RAG: predictable, cited, testable.
- Tools: the model chooses lookups, which adds steps we cannot predict.
- Agent: flexible but hard to test and expensive.
## 4. Why this one
It is the simplest level that meets the success metric of first contact within 24 hours, and every step can be tested.
## 5. What it will not do
It never decides, denies or pays a claim. A named adjuster approves before a claim is created or a letter sent.
## 6. Risks and when we revisit
If more than 10% of claims need a lookup the chain missed, or first contact is not under 24 hours for 95% of claims after 8 weeks, revisit the tools level.
"""

def test_lane_answers_check_out():
    assert check_lanes(dict(LANES))["passed"]
    wrong = dict(LANES); wrong["Deny a claim"] = "approve"
    r = check_lanes(wrong)
    assert not r["passed"] and r["actions"]["Deny a claim"][0] is False

def test_good_record_passes():
    assert check_decision_record(GOOD) == []

def test_template_fails_until_filled_in():
    issues = check_decision_record((ROOT / "docs/decision_record_template.md").read_text())
    assert any("empty" in i or "missing" in i for i in issues)

def test_record_problems_are_named():
    bad = GOOD.replace("revisit the tools level", "see how it goes").replace("10%", "some").replace("24 hours", "soon").replace("95%", "most").replace("8 weeks", "a while")
    assert any("measurable trigger" in i for i in check_decision_record(bad))
    none = GOOD.replace("Build the first release as a fixed chain with retrieval (RAG): extract the facts, look up the policy in code, retrieve clauses, answer with a citation, route by rules in code, draft a letter.", "Build the first release in the simplest way that works.")
    assert any("name the level" in i for i in check_decision_record(none))
    nogate = GOOD.replace("A named adjuster approves before a claim is created or a letter sent.", "")
    assert any("person approves" in i for i in check_decision_record(nogate))
    assert any("too long" in i for i in check_decision_record(GOOD + "word " * 400))

def test_levels_named():
    assert levels_named("a chain with RAG") == ["chain", "rag"]
