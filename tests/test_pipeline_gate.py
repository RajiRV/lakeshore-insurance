import pytest
from app import pipeline
from app.adapters import InMemoryClaimsSystem
from app.letter import draft_letter
from app.schemas import *

def result(route="fast_track", policy="LM-AUTO-000101"):
    c = ExtractedClaim(policy_number=policy, date_of_loss="2026-03-13", location="Hamilton", damage_type="collision", summary="rear ended")
    cov = CoverageAnswer(covered="yes", citations=[Citation(clause_id="AUTO-2.1")])
    tri = TriageDecision(route=route, reasons=[] if route == "fast_track" else ["injury"])
    return PipelineResult(claim=c, coverage=cov, triage=tri, letter=draft_letter(c, cov, tri, "Maya Chen", policy), policy={"policy_number": policy} if policy else None)

def test_gate_requires_named_adjuster():
    with pytest.raises(pipeline.ApprovalError) as e: pipeline.approve(result(), "  ", InMemoryClaimsSystem())
    assert e.value.status == 403

def test_gate_blocks_adjuster_route_without_override():
    with pytest.raises(pipeline.ApprovalError) as e: pipeline.approve(result("adjuster"), "john", InMemoryClaimsSystem())
    assert e.value.status == 409

def test_override_allows_and_is_idempotent():
    cs = InMemoryClaimsSystem()
    a = pipeline.approve(result("adjuster"), "john", cs, "Reviewed injury details with customer")
    b = pipeline.approve(result("adjuster"), "john", cs, "Reviewed injury details with customer")
    assert a["claim_id"] == b["claim_id"] and len(cs.claims) == 1 and a["approved_by"] == "john"

def test_no_policy_no_claim():
    with pytest.raises(pipeline.ApprovalError) as e: pipeline.approve(result(policy=None), "john", InMemoryClaimsSystem())
    assert e.value.status == 422

def test_letter_never_promises_payment():
    from app import guardrails as gr
    r = result(); assert gr.check_output(r.letter.body, own_policy="LM-AUTO-000101").ok

def test_sender_must_match_policyholder():
    from app.pipeline import sender_matches
    pol = {"holder_name": "Hannah Brooks"}
    assert sender_matches("From: Hannah Brooks\nDate: x", pol)
    assert sender_matches("From: Sunita, wife of Hannah Brooks\nDate: x", pol)
    assert not sender_matches("From: Chloe Martin\nDate: x", pol)
    assert sender_matches("From: unknown@example.com\nDate: x", pol)    # no usable name to compare
