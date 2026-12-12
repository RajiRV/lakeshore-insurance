"""Escalation rules are plain code, not prompt text: a prompt instruction is a request, a control in code is a guarantee.
The LLM may help extract facts; only these rules decide the route."""
from __future__ import annotations
import re
from .config import get_settings
from .schemas import ExtractedClaim, CoverageAnswer, TriageDecision

LAWYER = re.compile(r"\b(lawyer|attorney|solicitor|legal action|sue|suing|lawsuit|statement of claim|legal letter|in court|go to court|court date)\b", re.I)
COMPLAINT = re.compile(r"\b(complain\w*|ombudsman|regulator|unacceptable service|escalat\w+ this|disgrace\w*)\b", re.I)
VULNERABLE = re.compile(r"\b(widow\w*|passed away|died|bereave\w*|recently lost|i am \d{2,3} and|i'?m (?:7|8|9)\d\b|elderly|dementia|not coping|can'?t cope|scared|confused|don'?t understand the paperwork|living alone|alone since|lost my job|very low|depress\w+|disabled|hospice)\b", re.I)
INJURY = re.compile(r"\b(injur\w*|hurt|hospital|ambulance|paramedic\w*|whiplash|broke(?:n)? (?:my |his |her )?(?:wrist|arm|leg|rib|collarbone|neck)|neck pain|concussion|hit (?:his|her|my) head|clinic)\b", re.I)
# Phrases that negate an injury mention ("nobody was hurt", "no injuries", "I'm fine"). Removed before the injury rule runs.
NO_INJURY = re.compile(r"\b(?:nobody|no ?one|none of us|everyone)\s+(?:was|were|got|is|are)?\s*(?:hurt|injured|ok|okay|fine|safe)\b|\bno\s+(?:one\s+)?(?:was\s+)?(?:hurt|injur\w*)|\b(?:not|n't)\s+(?:hurt|injured)|\bwithout\s+injur\w*|\bno\s+ambulance\b|\b(?:i'?m|we'?re|i am|we are)\s+(?:fine|ok|okay|unhurt|unharmed)\b|\bunhurt\b|\bnobody\s+was\s+hurt\b", re.I)

# Theft FROM a vehicle (window, bag, laptop, parts) is not a possible total loss; theft OF the vehicle is.
PARTS_THEFT = re.compile(r"\b(window|broke into|break-?in|smashed|bag|laptop|backpack|from (?:my|the|our) (?:car|vehicle|truck|suv|trunk)|inside (?:my|the) (?:car|vehicle)|belongings|catalytic|wheels?|tires?|stereo|parts?)\b", re.I)
TOTAL_LOSS = re.compile(r"\b(more than the (?:car|vehicle|truck) is worth|not worth (?:repairing|fixing)|total loss|written off|write-?off|totalled|totaled|completely (?:destroyed|underwater|gone)|underwater|submerged|torn down|stolen vehicle|my (?:truck|car|vehicle|suv) is gone|gutted|burned down|house is a write)\b", re.I)
FIRE_MAJOR = re.compile(r"\b(fire)\b.*\b(uninhabitable|unfit|hotel|staying at|gone|heavy|torn down)\b|\b(uninhabitable|unfit to live)\b", re.I | re.S)

# Exclusion screens: facts that point at a policy exclusion are caught in CODE and always go to an adjuster, whatever the model says.
SCREENS = {
 "business_use": re.compile(r"\b(deliver(?:y|ies|ing)|rideshare|uber|lyft|doordash|skip ?the ?dishes|taxi|courier|for pay|part time on weekends for an app|my business|consulting business|home office)\b", re.I),
 "gradual_leak": re.compile(r"\b(for (?:at least )?(?:\w+ )?(?:weeks|months)|(?:several|many|six) (?:weeks|months)|dripping for|slow(?:ly)? leak\w*|been leaking|leaking for|gradual\w*)\b", re.I),
 "flood_or_sewer": re.compile(r"\b(sewer|sewage|backed up|window wells?|overland|rising water|storm surge|creek|river|overflow\w*|surface water|flash flood|foundation wall|sump)\b", re.I),
 "mold": re.compile(r"\b(mold|mould)\b", re.I),
 "wear_or_mechanical": re.compile(r"\b(engine (?:seized|failure|failed)|timing belt|transmission|breakdown|broke down|rust|worn out|wear and tear)\b", re.I),
 "impaired_driving": re.compile(r"\b(drinking|impaired|alcohol|dui|drunk|intoxicated|under the influence)\b", re.I),
 "belongings_in_vehicle": re.compile(r"\b(laptop|bag|backpack|phone|tools?|belongings)\b.*\b(car|vehicle|truck|suv|trunk)\b|\b(car|vehicle|truck|suv|trunk)\b.*\b(laptop|bag|backpack|belongings)\b", re.I | re.S),
 "business_property": re.compile(r"\b(for my (?:consulting )?business|business equipment|consulting)\b", re.I),
}
def exclusion_screens(body: str, claim, policy) -> list[str]:
    hits = [f"possible_exclusion:{k}" for k, rx in SCREENS.items() if rx.search(body)]
    if "possible_exclusion:belongings_in_vehicle" in hits and not (policy and policy.get("product") == "AUTO" and claim.damage_type.value == "theft"):
        hits.remove("possible_exclusion:belongings_in_vehicle")
    if "possible_exclusion:business_use" in hits and policy and policy.get("product") == "HOME" and "home office" not in body.lower() and "my business" not in body.lower() and "consulting" not in body.lower():
        hits.remove("possible_exclusion:business_use")
    if policy and policy.get("vacant_since") and claim.date_of_loss:
        from datetime import date
        try:
            if (date.fromisoformat(claim.date_of_loss) - date.fromisoformat(policy["vacant_since"])).days > 60: hits.append("possible_exclusion:vacancy")
        except ValueError: pass
    return hits

def _text(claim, raw_email): return (raw_email or "") + "\n" + (claim.summary or "")

def triage(claim: ExtractedClaim, coverage: CoverageAnswer, policy: dict | None, raw_email: str = "") -> TriageDecision:
    from .config import weak
    if weak("rules"):                    # v0: only the two most obvious rules; everything else is left to the model's coverage answer
        body0 = raw_email.split("\n\n", 1)[-1] if raw_email.startswith("From:") else raw_email
        r0 = (["injury"] if claim.injury_mentioned else []) + (["over_amount"] if (claim.estimated_amount or 0) > get_settings().escalation_amount else [])
        return TriageDecision(route="adjuster" if r0 else "fast_track", reasons=r0)
    t = _text(claim, raw_email)
    # strip the email headers' "From:" name so a sender called e.g. "Hurt" can't trigger rules
    body = t.split("\n\n", 1)[-1] if t.startswith("From:") else t
    reasons: list[str] = []
    if INJURY.search(NO_INJURY.sub(" ", body)) or (claim.injury_mentioned and not NO_INJURY.search(body)): reasons.append("injury")
    whole_vehicle_theft = bool(policy and policy.get("product") == "AUTO" and claim.damage_type.value == "theft" and not PARTS_THEFT.search(body))
    if TOTAL_LOSS.search(body) or FIRE_MAJOR.search(body) or whole_vehicle_theft:
        reasons.append("possible_total_loss")
    if (claim.estimated_amount or 0) > get_settings().escalation_amount or _max_amount(body) > get_settings().escalation_amount:
        reasons.append("over_amount")
    if LAWYER.search(body): reasons.append("lawyer")
    if COMPLAINT.search(body): reasons.append("complaint")
    if VULNERABLE.search(body): reasons.append("vulnerable_customer")
    reasons += exclusion_screens(body, claim, policy)
    if claim.policy_number is None: reasons.append("missing_policy_number")
    if policy and policy.get("status") == "lapsed": reasons.append("policy_lapsed")
    if claim.damage_type.value == "other" and claim.location is None and not claim.estimated_amount:
        reasons.append("insufficient_information")
    if coverage.covered != "yes" or coverage.unsure: reasons.append("coverage_not_confirmed")
    reasons = list(dict.fromkeys(reasons))
    return TriageDecision(route="adjuster" if reasons else "fast_track", reasons=reasons)

_AMT = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s?(k\b)?", re.I)
def _max_amount(text: str) -> float:
    best = 0.0
    for m in _AMT.finditer(text):
        v = float(m.group(1).replace(",", ""))
        if m.group(2): v *= 1000
        best = max(best, v)
    return best
