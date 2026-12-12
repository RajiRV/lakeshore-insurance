"""FastAPI backend. The UI calls these endpoints. The approval gate is enforced here, in code."""
from __future__ import annotations
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app import pipeline, extraction, coverage as cov, retrieval, tracing, guardrails as gr
from app.config import get_settings
from app.schemas import ExtractedClaim, CoverageAnswer, TriageDecision, PipelineResult
from app.triage import triage as run_triage
from app.letter import draft_letter
from app.adapters import NotFound
from .deps import systems
from mock_systems import policy_api, claims_api

app = FastAPI(title="Lakeshore FNOL Assistant", version="1.0")
app.include_router(policy_api.router, prefix="/mock/policy", tags=["mock policy system"])
app.include_router(claims_api.router, prefix="/mock/claims", tags=["mock claims system"])
_ready = {"index": False}

@app.on_event("startup")
def _startup():
    try: retrieval.ensure_index(); _ready["index"] = True
    except Exception as e: print("index not ready:", e)

class EmailIn(BaseModel): email: str
class CoverageIn(BaseModel): claim: ExtractedClaim; email: str = ""
class TriageIn(BaseModel): claim: ExtractedClaim; coverage: CoverageAnswer; email: str = ""
class ApproveIn(BaseModel):
    result: PipelineResult
    approved_by: str = ""
    override_reason: str | None = None
class FeedbackIn(BaseModel): trace_id: str; score: int; comment: str | None = None

@app.get("/health")
def health(): return {"status": "ok", "model": get_settings().model, "index_loaded": _ready["index"]}

@app.post("/extract", response_model=ExtractedClaim)
def extract(b: EmailIn):
    try: return extraction.extract(b.email)
    except extraction.ExtractionError as e: raise HTTPException(502, str(e))

@app.post("/coverage", response_model=CoverageAnswer)
def coverage(b: CoverageIn):
    ps, _ = systems()
    policy = None
    if b.claim.policy_number:
        try: policy = ps.get_policy(b.claim.policy_number)
        except NotFound: pass
    return cov.answer_coverage(b.claim, policy, b.email)

@app.post("/triage", response_model=TriageDecision)
def triage(b: TriageIn):
    ps, _ = systems(); policy = None
    if b.claim.policy_number:
        try: policy = ps.get_policy(b.claim.policy_number)
        except NotFound: pass
    return run_triage(b.claim, b.coverage, policy, b.email)

@app.post("/run", response_model=PipelineResult)
def run(b: EmailIn):
    ps, _ = systems()
    return pipeline.run(b.email, ps)

@app.post("/approve")
def approve(b: ApproveIn):
    _, cs = systems()
    try: return pipeline.approve(b.result, b.approved_by, cs, b.override_reason)
    except pipeline.ApprovalError as e: raise HTTPException(e.status, e.msg)

@app.post("/feedback", status_code=204)
def feedback(b: FeedbackIn):
    tracing.score(b.trace_id, "user_feedback", 1 if b.score > 0 else 0, b.comment)
