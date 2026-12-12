from fastapi.testclient import TestClient
from tests.test_pipeline_gate import result
import api.main as m

def client():
    m.app.router.on_startup.clear()          # don't build the index in unit tests
    return TestClient(m.app)

def test_health():
    assert client().get("/health").json()["status"] == "ok"

def test_approve_gate_over_http():
    c = client()
    body = lambda **kw: {"result": result("adjuster", "LM-AUTO-000101").model_dump(mode="json"), **kw}
    assert c.post("/approve", json=body(approved_by="")).status_code == 403
    assert c.post("/approve", json=body(approved_by="john")).status_code == 409
    ok = c.post("/approve", json=body(approved_by="john", override_reason="Spoke to customer; no injury after all"))
    assert ok.status_code == 200 and ok.json()["claim_id"].startswith("CLM-2026-")

def test_mock_systems_mounted():
    assert client().get("/mock/policy/policies/LM-HOME-000201").json()["product"] == "HOME"
