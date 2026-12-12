"""Typed data passed between steps. Pydantic validates what the model returns, so bad output fails loudly and early."""
from __future__ import annotations
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator
import re

POLICY_RE = re.compile(r"LM-(?:AUTO|HOME)-\d{6}")

class DamageType(str, Enum):
    collision="collision"; theft="theft"; fire="fire"; water="water"; wind_hail="wind_hail"
    glass="glass"; animal="animal"; vandalism="vandalism"; liability="liability"; other="other"

class ExtractedClaim(BaseModel):
    date_of_loss: Optional[str] = Field(None, description="YYYY-MM-DD, or null if not stated")
    location: Optional[str] = None
    damage_type: DamageType = DamageType.other
    policy_number: Optional[str] = None
    summary: str = ""
    estimated_amount: Optional[float] = None
    injury_mentioned: bool = False
    missing_fields: list[str] = []

    @field_validator("date_of_loss")
    @classmethod
    def _date(cls, v):
        if v in (None, "", "null"): return None
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v): raise ValueError("date_of_loss must be YYYY-MM-DD")
        return v
    @field_validator("policy_number")
    @classmethod
    def _pol(cls, v):
        if v in (None, "", "null"): return None
        m = POLICY_RE.search(v.upper())
        return m.group(0) if m else None     # anything that isn't a real-looking policy number becomes "missing"

class Citation(BaseModel):
    clause_id: str
    quote: str = ""

class CoverageAnswer(BaseModel):
    covered: Literal["yes", "no", "unclear"] = "unclear"
    explanation: str = ""
    citations: list[Citation] = []
    unsure: bool = False
    notice: str = "Coverage is confirmed by a Lakeshore adjuster. This is not a promise of payment."

class TriageDecision(BaseModel):
    route: Literal["fast_track", "adjuster"]
    reasons: list[str] = []

class DraftLetter(BaseModel):
    subject: str
    body: str

class PipelineResult(BaseModel):
    claim: ExtractedClaim
    coverage: CoverageAnswer
    triage: TriageDecision
    letter: DraftLetter
    policy: Optional[dict] = None
    trace_id: Optional[str] = None
    flags: list[str] = []
