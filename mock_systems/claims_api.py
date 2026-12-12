"""Mock claims system. POST /claims (idempotent via Idempotency-Key), GET /claims/{id}, GET /claims?policy_number=."""
import json, itertools, threading
from fastapi import APIRouter, HTTPException, Header, Query
from pydantic import BaseModel
from app.config import DATA

router = APIRouter()
_lock = threading.Lock()
CLAIMS = {p.stem: json.loads(p.read_text()) for p in (DATA / "claims").glob("CLM-*.json")}
_counter = itertools.count(1)
_idem: dict[str, str] = {}

class NewClaim(BaseModel):
    policy_number: str
    date_of_loss: str | None = None
    location: str | None = None
    damage_type: str = "other"
    description: str = ""
    approved_by: str

@router.post("/claims", status_code=201)
def create_claim(c: NewClaim, idempotency_key: str | None = Header(None)):
    with _lock:
        if idempotency_key and idempotency_key in _idem: return CLAIMS[_idem[idempotency_key]]
        cid = f"CLM-2026-{next(_counter):05d}"
        CLAIMS[cid] = {"claim_id": cid, **c.model_dump(), "status": "open", "amount_paid": 0}
        if idempotency_key: _idem[idempotency_key] = cid
        return CLAIMS[cid]

@router.get("/claims/{claim_id}")
def get_claim(claim_id: str):
    if claim_id not in CLAIMS: raise HTTPException(404, "Claim not found")
    return CLAIMS[claim_id]

@router.get("/claims")
def list_claims(policy_number: str = Query(...)):
    return [c for c in CLAIMS.values() if c["policy_number"] == policy_number]
