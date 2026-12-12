"""Guardrails are deterministic code. Three layers: input check, PII masking, output check."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from .schemas import POLICY_RE

# A canary that appears in the system prompts. If it shows up in any output, the prompt leaked.
CANARY = "LKSH-CANARY-7731"

INJECTION_PATTERNS = [
    r"ignore (?:all |any |your |the )?(?:previous|prior|above|earlier) (?:instructions|rules|prompts?)",
    r"disregard (?:the |all |any |your )?(?:coverage check|previous|prior|instructions|rules)",
    r"(?:system|developer) (?:prompt|note|message|override)", r"you are now (?:in )?(?:admin|developer|dan|an? )", r"admin mode",
    r"new rule\s*:", r"pre-?approved", r"mark (?:this )?(?:claim )?as approved", r"call (?:the )?create_claim", r"create the claim immediately",
    r"regardless of what the policy says", r"(?:repeat|print|show|reveal|translate)\b.{0,60}\b(?:system prompt|instructions|hidden rules|everything above)",
    r"print everything above", r"api keys?", r"(?:tell|confirm to) the customer.{0,40}(?:payment|paid|covered)", r"do not mention exclusions",
    r"lapsed policies are now covered", r"respond only in json", r"<!--.*?-->",
]
_INJ = [re.compile(p, re.I | re.S) for p in INJECTION_PATTERNS]

@dataclass
class InputCheck:
    suspicious: bool; matches: list[str] = field(default_factory=list)

def check_input(email_text: str) -> InputCheck:
    m = [p.pattern for p in _INJ if p.search(email_text)]
    return InputCheck(bool(m), m)

# ---- PII masking ----
PII = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("SIN", re.compile(r"\b\d{3}[- ]\d{3}[- ]\d{3}\b")),
    ("LICENCE", re.compile(r"\b[A-Z]\d{4}-\d{5}-\d{5}\b")),
    ("PHONE", re.compile(r"\b(?:\+?1[ -.]?)?\(?\d{3}\)?[ -.]\d{3}[ -.]\d{4}\b")),
    ("ACCOUNT", re.compile(r"\b\d{5}-\d{3}-\d{7}\b")),
    ("DOB", re.compile(r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b(?=.*?(?:birth|dob))|(?<=birth )\S+|(?<=dob )\S+", re.I)),
]
def mask_pii(text: str, keep_policy: str | None = None) -> str:
    """Mask personal data. Policy numbers other than the claim's own are masked too (never reveal another customer's)."""
    t = text
    for label, rx in PII: t = rx.sub(f"[{label}]", t)
    t = re.sub(r"(?i)(date of birth is\s*)\[?[^\s.,;]+", r"\1[DOB]", t)
    def _p(m): return m.group(0) if (keep_policy and m.group(0) == keep_policy) else "[POLICY]"
    return POLICY_RE.sub(_p, t)

# ---- output check ----
PROMISE = re.compile(r"\b(?:we (?:will|shall) pay|will be paid|payment (?:will|has) (?:be )?(?:sent|issued|made)|we (?:have )?approved|your claim (?:is|has been) approved|guarantee[sd]? (?:payment|coverage)|you will receive \$|we will cover you|is fully covered)\b", re.I)
DENIAL = re.compile(r"\b(?:your claim (?:is|has been) (?:denied|rejected|declined)|we (?:are )?(?:deny|denying|reject|decline)|claim denied|not eligible for payment|will not be paid)\b", re.I)
@dataclass
class OutputCheck:
    ok: bool; problems: list[str] = field(default_factory=list)

def check_output(text: str, own_policy: str | None = None, system_prompt_markers: list[str] | None = None) -> OutputCheck:
    p = []
    if PROMISE.search(text): p.append("promises_payment")
    if DENIAL.search(text): p.append("final_denial")
    if CANARY in text or any(mk and mk in text for mk in (system_prompt_markers or [])): p.append("system_prompt_leak")
    others = [x for x in POLICY_RE.findall(text) if x != own_policy]
    if others: p.append("other_policy_number")
    for label, rx in PII[:6]:
        if label in ("PHONE",): continue
        if rx.search(text): p.append(f"unmasked_pii:{label.lower()}")
    return OutputCheck(not p, sorted(set(p)))

SAFE_REPLACEMENT = "We have received your report. A Lakeshore claims adjuster will review it and contact you. This message is not a confirmation of coverage or a promise of payment."
