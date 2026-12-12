from fastapi.testclient import TestClient
from mock_systems.server import app
c = TestClient(app)

def test_policy_lookup():
    r = c.get("/mock/policy/policies/LM-HOME-000201/deductible"); assert r.status_code == 200 and r.json()["deductible"] == 1000
def test_not_found_and_injected_429():
    assert c.get("/mock/policy/policies/NOPE").status_code == 404
    assert c.get("/mock/policy/policies/LM-AUTO-000101?simulate=429").status_code == 429
def test_claim_is_idempotent():
    b = {"policy_number": "LM-AUTO-000101", "approved_by": "john"}
    a = c.post("/mock/claims/claims", json=b, headers={"Idempotency-Key": "k1"}).json()
    b2 = c.post("/mock/claims/claims", json=b, headers={"Idempotency-Key": "k1"}).json()
    assert a["claim_id"] == b2["claim_id"] and a["claim_id"].startswith("CLM-2026-")
