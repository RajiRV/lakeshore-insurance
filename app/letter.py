"""Acknowledgment letter: deterministic template, so it can never promise payment or state a final decision."""
from .schemas import ExtractedClaim, CoverageAnswer, TriageDecision, DraftLetter

def draft_letter(claim: ExtractedClaim, coverage: CoverageAnswer, triage: TriageDecision, holder_name: str | None, policy_number: str | None) -> DraftLetter:
    name = holder_name or "Policyholder"
    facts = []
    if claim.date_of_loss: facts.append(f"Date of loss: {claim.date_of_loss}")
    if claim.location: facts.append(f"Location: {claim.location}")
    facts.append(f"Type of loss: {claim.damage_type.value.replace('_', ' ')}")
    if policy_number: facts.append(f"Policy number: {policy_number}")
    missing = [m.replace("_", " ") for m in claim.missing_fields]
    ask = (f"\nTo help us, please send us: {', '.join(missing)}." if missing else "")
    nxt = ("A Lakeshore claims adjuster will review your report and contact you within one business day." if triage.route == "fast_track"
           else "Your report has been passed to a Lakeshore claims adjuster, who will review it carefully and contact you as soon as possible.")
    body = f"""Dear {name},

Thank you for telling us about your loss. We are sorry this has happened. We have received your report with these details:

{chr(10).join('- ' + f for f in facts)}
{ask}
What happens next: {nxt}

Please keep any photos, receipts and repair estimates, and take reasonable steps to protect your property from further damage.

This letter confirms that we received your report. It is not a decision on your claim and is not a promise of payment. Whether your loss is covered, and any amount we pay, will be decided by a claims adjuster after they review your policy and your claim.

Lakeshore Mutual Claims"""
    return DraftLetter(subject="We have received your claim report", body=body)
