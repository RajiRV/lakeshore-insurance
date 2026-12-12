"""Mock policy system. GET /policies/{n}, /policies/{n}/limits, /policies/{n}/deductible.
Failure injection for lecture 7.4: ?simulate=timeout|429|500, or env MOCK_FAILURE_RATE=0.3."""
import json, os, random, time
from fastapi import APIRouter, HTTPException, Query
from app.config import DATA

router = APIRouter()
def _load(): return {p["policy_number"]: p for p in json.loads((DATA / "claims" / "policies.json").read_text())}
POLICIES = _load()

def _maybe_fail(simulate):
    mode = simulate
    if not mode and random.random() < float(os.environ.get("MOCK_FAILURE_RATE", "0")):
        mode = random.choice(["timeout", "429", "500"])
    if mode == "timeout": time.sleep(float(os.environ.get("MOCK_TIMEOUT_SECONDS", "15")))
    elif mode == "429": raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "1"})
    elif mode == "500": raise HTTPException(500, "Internal error")

def _get(n):
    p = POLICIES.get(n)
    if not p: raise HTTPException(404, f"Policy {n} not found")
    return p

@router.get("/policies/{policy_number}")
def policy(policy_number: str, simulate: str | None = Query(None)):
    _maybe_fail(simulate); return _get(policy_number)

@router.get("/policies/{policy_number}/limits")
def limits(policy_number: str, simulate: str | None = Query(None)):
    _maybe_fail(simulate); p = _get(policy_number)
    keys = ["dwelling_limit","other_structures_limit","personal_property_limit","additional_living_expenses_limit","liability_limit"] if p["product"]=="HOME" else ["liability_limit","rental_reimbursement"]
    return {"policy_number": policy_number, **{k: p[k] for k in keys if k in p}}

@router.get("/policies/{policy_number}/deductible")
def deductible(policy_number: str, simulate: str | None = Query(None)):
    _maybe_fail(simulate); p = _get(policy_number)
    d = {"deductible": p["deductible"]} if p["product"]=="HOME" else {"collision_deductible": p["collision_deductible"], "comprehensive_deductible": p["comprehensive_deductible"]}
    return {"policy_number": policy_number, **d}
