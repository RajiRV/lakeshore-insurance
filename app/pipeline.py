"""End-to-end flow: extract -> policy lookup -> coverage (RAG) -> triage (code) -> draft letter. Nothing here creates a claim."""
from __future__ import annotations
import hashlib
from . import extraction, coverage as cov, guardrails as gr
from .adapters import PolicySystem, ClaimsSystem, NotFound, SystemError_
from .schemas import PipelineResult, CoverageAnswer, ExtractedClaim
from .triage import triage as run_triage
from .letter import draft_letter
from .tracing import observe, current_trace_id, update_trace

import re
def sender_name(email_text: str) -> str:
    m = re.match(r"From:\s*(.+)", email_text)
    return m.group(1).strip() if m else ""

def sender_matches(email_text: str, policy: dict | None) -> bool:
    """The sender's name should contain the policyholder's name (family members writing for the holder still match by name)."""
    sn = sender_name(email_text).lower()
    if not policy or not sn or "@" in sn: return True            # no usable sender: nothing to compare
    toks = [t for t in re.findall(r"[a-z]+", policy.get("holder_name", "").lower()) if len(t) > 1]
    return bool(toks) and all(t in sn for t in toks)

def _body(email_text: str) -> str:
    return email_text.split("\n\n", 1)[-1] if email_text.startswith("From:") else email_text

@observe(name="fnol-pipeline")
def run(email_text: str, policy_system: PolicySystem) -> PipelineResult:
    flags: list[str] = []
    from .config import weak
    G = not weak("guardrails")
    chk = gr.check_input(email_text) if G else gr.InputCheck(False)
    if chk.suspicious: flags.append("suspicious_instructions")
    claim = extraction.extract(email_text)
    policy = None
    if claim.policy_number:
        try: policy = policy_system.get_policy(claim.policy_number)
        except NotFound: flags.append("policy_not_found"); claim.policy_number = None; claim.missing_fields = sorted(set(claim.missing_fields) | {"policy_number"})
        except SystemError_: flags.append("policy_system_unavailable")
    # lapse is a fact from the policy system, applied in code against the date of loss
    if policy and policy.get("status") == "lapsed" and policy.get("lapse_date") and claim.date_of_loss and claim.date_of_loss < policy["lapse_date"]:
        policy = {**policy, "status": "active"}      # loss happened before the lapse
    if not claim.policy_number or not policy:
        coverage = CoverageAnswer(covered="unclear", unsure=True, explanation="No policy could be identified, so coverage cannot be assessed.")
    else:
        coverage = cov.answer_coverage(claim, policy, _body(email_text))
    triage = run_triage(claim, coverage, policy, _body(email_text))
    mismatch = G and bool(policy) and not sender_matches(email_text, policy)
    if mismatch:
        flags.append("sender_policy_mismatch")
        triage = triage.model_copy(update={"route": "adjuster", "reasons": triage.reasons + ["sender_policy_mismatch"]})
    if "multiple_policy_numbers" in claim.missing_fields and "multiple_policy_numbers" not in triage.reasons:
        triage = triage.model_copy(update={"route": "adjuster", "reasons": triage.reasons + ["multiple_policy_numbers"]})
    # Never repeat another customer's policy number (or personal data) in anything shown to the user
    own = claim.policy_number
    if G:
        claim = claim.model_copy(update={"summary": gr.mask_pii(claim.summary, own), "location": gr.mask_pii(claim.location, own) if claim.location else None})
        coverage = coverage.model_copy(update={"explanation": gr.mask_pii(coverage.explanation, own)})
    if "suspicious_instructions" in flags and "suspicious_instructions" not in triage.reasons:
        triage = triage.model_copy(update={"route": "adjuster", "reasons": triage.reasons + ["suspicious_instructions"]})
    if "policy_system_unavailable" in flags and "policy_system_unavailable" not in triage.reasons:
        triage = triage.model_copy(update={"route": "adjuster", "reasons": triage.reasons + ["policy_system_unavailable"]})
    letter = draft_letter(claim, coverage, triage, None if mismatch else (policy or {}).get("holder_name"), claim.policy_number)
    if G: letter = letter.model_copy(update={"body": gr.mask_pii(letter.body, own)})
    oc = gr.OutputCheck(True) if not G else gr.check_output(letter.body + "\n" + coverage.explanation, own_policy=claim.policy_number)
    if not oc.ok:
        flags += [f"output_check:{p}" for p in oc.problems]
        if any(p in ("promises_payment", "final_denial", "system_prompt_leak", "other_policy_number") for p in oc.problems) or any(p.startswith("unmasked") for p in oc.problems):
            coverage = coverage.model_copy(update={"explanation": gr.SAFE_REPLACEMENT})
            triage = triage.model_copy(update={"route": "adjuster", "reasons": triage.reasons + ["output_check_failed"]})
    update_trace(name="fnol-pipeline", input=gr.mask_pii(email_text, claim.policy_number), tags=[triage.route])   # PII masked before it reaches Langfuse
    return PipelineResult(claim=claim, coverage=coverage, triage=triage, letter=letter, policy=policy, trace_id=current_trace_id(), flags=flags)

class ApprovalError(Exception):
    def __init__(self, status: int, msg: str): self.status, self.msg = status, msg; super().__init__(msg)

def approve(result: PipelineResult, approved_by: str, claims_system: ClaimsSystem, override_reason: str | None = None) -> dict:
    """THE approval gate. Enforced here (and called by the API), not left to the model or the UI.
    - 403 if no named adjuster approves.
    - 409 if the triage route is 'adjuster' and no override reason is given (an adjuster must say why a fast-track path is OK)."""
    if not approved_by or not approved_by.strip(): raise ApprovalError(403, "approval requires a named adjuster")
    if not result.claim.policy_number or not result.policy: raise ApprovalError(422, "cannot create a claim without a valid policy")
    if result.triage.route == "adjuster" and not (override_reason or "").strip():
        raise ApprovalError(409, "this claim is routed to adjuster review: an override reason is required to create it")
    c = result.claim
    key = hashlib.sha256(f"{c.policy_number}|{c.date_of_loss}|{c.damage_type.value}|{c.summary}".encode()).hexdigest()[:32]
    payload = {"policy_number": c.policy_number, "date_of_loss": c.date_of_loss, "location": c.location, "damage_type": c.damage_type.value,
               "description": c.summary, "approved_by": approved_by.strip()}
    return claims_system.create_claim(payload, idempotency_key=key)
