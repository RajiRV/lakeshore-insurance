import json, pytest
from app.adapters import InMemoryPolicySystem, NotFound
from app.tools import make_dispatcher, TOOL_DEFS
from app.schemas import ExtractedClaim
from app import retrieval

PS = InMemoryPolicySystem([{"policy_number": "LM-HOME-000201", "product": "HOME", "deductible": 1000, "dwelling_limit": 400000}])

def test_no_tool_can_approve_or_pay():
    names = {t["function"]["name"] for t in TOOL_DEFS}
    assert names == {"lookup_policy", "get_limits", "get_deductible"} and not any("claim" in n or "approve" in n or "pay" in n for n in names)

def test_dispatcher_errors_are_data_and_scoped():
    d = make_dispatcher(PS, allowed_policy="LM-HOME-000201")
    assert json.loads(d("get_deductible", {"policy_number": "LM-HOME-000201"}))["deductible"] == 1000
    assert "not permitted" in json.loads(d("lookup_policy", {"policy_number": "LM-HOME-000202"}))["error"]
    assert "unknown tool" in json.loads(d("create_claim", {}))["error"]

def test_schema_cleans_bad_values():
    c = ExtractedClaim(policy_number="my policy is LM-AUTO-000101 ok", date_of_loss="null")
    assert c.policy_number == "LM-AUTO-000101" and c.date_of_loss is None
    assert ExtractedClaim(policy_number="12345").policy_number is None
    with pytest.raises(ValueError): ExtractedClaim(date_of_loss="March 3")

def test_clause_chunking_keeps_ids_and_marks_support():
    chunks = retrieval.load_policy_chunks()
    ids = {c.clause_id for c in chunks}
    assert {"AUTO-2.2", "HOME-3.3", "HOME-2.1"} <= ids and "FLOOD-1.1" not in ids       # flood is held back until Section 11
    assert next(c for c in chunks if c.clause_id == "AUTO-11.2").kind == "support"
    assert next(c for c in chunks if c.clause_id == "AUTO-2.2").kind == "operative"
    assert all(len(c.text.split()) <= retrieval.MAX_WORDS for c in chunks)

def test_quote_check_is_deterministic():
    from evals.judges import quote_supported
    clause = "We do not cover loss caused by water that escapes gradually over a period of 14 days or more."
    assert quote_supported("water that escapes gradually over a period of 14 days", clause)
    assert not quote_supported("Lakeshore will pay $400 for a new windshield", clause)
