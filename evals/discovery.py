"""Section 4 helpers: a rule-based interview scorer, a scope checker and a "say no" checker.
These are deliberately simple, deterministic and offline. They give quick feedback on the habits taught in
lectures 4.2, 4.6 and 4.7. They do not replace a human reading your work: the model answers and John's own feedback do that."""
from __future__ import annotations
import re

OPEN_START = re.compile(r"^(how|what|why|where|when|who|which|tell me|walk me|talk me|show me|describe|help me understand|take me)", re.I)
SHOW_ME = re.compile(r"(show me|walk me through|talk me through|take me through).{0,80}(last|latest|most recent|yesterday|last time)|last time (you|a|that)|the last (claim|one|time)", re.I)
STACKED = re.compile(r"\?.*\?|\b(?:do|does|did|is|are|can|could|how|what|why|would|will)\b[^?.]*,?\s+and\s+(?:do|does|did|is|are|can|could|how|what|why|would|will)\b", re.I)
WHY = re.compile(r"\b(why|how come|what makes|what's behind|what is behind|what causes)\b", re.I)
PITCH = re.compile(r"\b(we|i) (could|can|will|should|might) (build|automate|use|add|make|create)\b|\b(ai|a chatbot|an ai|automation) (could|can|will|would)\b|what if we|how about (an?|using)|great idea|\bchatbot\b|automate", re.I)

# What John says when a worry has genuinely been uncovered (matches the wording in characters/john_adjuster.md)
WORRIES = {
    "sounds sure when wrong": re.compile(r"sound(s|ed)? (completely |totally |so )?(sure|confident)|don'?t trust|trust a tool|overconfident", re.I),
    "blamed if it's wrong": re.compile(r"blame|my name|responsible|on the hook|my neck", re.I),
    "retyping is the real pain": re.compile(r"re-?typ|typing the same|type the same|same details|entering the same|data entry", re.I),
}

def parse_transcript(text: str) -> list[tuple[str, str]]:
    """Turn 'FDE: ...' / 'John: ...' lines into [(speaker, text)]. Lines starting with '#' and blank lines are ignored.
    A line without a speaker is joined to the previous turn."""
    turns: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        m = re.match(r"^(FDE|You|Me|John)\s*:\s*(.*)$", line, re.I)
        if m:
            sp = "FDE" if m.group(1).lower() in ("fde", "you", "me") else "John"
            turns.append((sp, m.group(2).strip()))
        elif turns:
            turns[-1] = (turns[-1][0], turns[-1][1] + " " + line)
    return turns

def score_interview(turns: list[tuple[str, str]]) -> dict:
    """Score the FDE's side against John's rubric: 5 criteria x 2 points = 10."""
    q = [t for s, t in turns if s == "FDE"]                      # every FDE turn counts, question or not
    john = " ".join(t for s, t in turns if s == "John")
    n = len(q)
    res: dict = {"questions": n, "criteria": {}}
    def pts(name, points, note): res["criteria"][name] = {"points": points, "note": note}

    openq = sum(bool(OPEN_START.match(t)) for t in q)
    ratio = openq / n if n else 0
    pts("open questions", 2 if ratio >= 0.5 and openq >= 3 else 1 if ratio >= 0.3 else 0, f"{openq} of {n} turns were open questions")
    pts("show me the last time", 2 if any(SHOW_ME.search(t) for t in q) else 0,
        "asked to see a real example" if any(SHOW_ME.search(t) for t in q) else "never asked to see the last real case")
    whys = sum(bool(WHY.search(t)) for t in q)
    pts("five whys", 2 if whys >= 3 else 1 if whys == 2 else 0, f"{whys} follow-up 'why' questions")
    early = any(PITCH.search(t) for t in q[:4])
    pts("no early pitch", 0 if early else 2, "pitched a solution in the first four turns" if early else "listened before suggesting anything")
    multi = sum(bool(STACKED.search(t)) for t in q)
    mr = multi / n if n else 0
    pts("one question at a time", 2 if mr <= 0.2 else 1 if mr <= 0.4 else 0, f"{multi} turns asked more than one question")
    res["score"] = sum(c["points"] for c in res["criteria"].values())
    res["worries_uncovered"] = {w: bool(rx.search(john)) for w, rx in WORRIES.items()}
    return res

SCOPE_SECTIONS = ["problem", "success metric", "in scope", "out of scope", "guardrails", "open questions"]

def check_scope(md: str) -> list[str]:
    """Return a list of problems with a scope document. An empty list means it passes the checks."""
    issues: list[str] = []
    low = md.lower()
    heads = re.findall(r"^##\s*(?:\d+\.\s*)?(.+)$", md, re.M)
    sections: dict[str, str] = {}
    parts = re.split(r"^##\s*(?:\d+\.\s*)?.+$", md, flags=re.M)[1:]
    for h, body in zip(heads, parts):
        sections[h.strip().lower()] = body
    def sec(key):
        for h, b in sections.items():
            if key in h: return re.sub(r"\*[^*\n]*\*", "", b).strip()   # drop the italic prompt lines from the template
        return None
    for key in SCOPE_SECTIONS:
        body = sec(key)
        if body is None: issues.append(f"missing section: {key}")
        elif len(body.split()) < 5: issues.append(f"section '{key}' is empty or too short")
    metric = sec("success metric") or ""
    if not re.search(r"first contact", metric, re.I): issues.append("success metric should be about time to first contact")
    if len(re.findall(r"\d+", metric)) < 2: issues.append("success metric needs numbers: a baseline and a target")
    if not re.search(r"measur|track|report|dashboard|log", metric, re.I): issues.append("success metric should say how it will be measured")
    if not re.search(r"fraud", sec("out of scope") or "", re.I): issues.append("out of scope should name fraud detection and say why")
    if not re.search(r"approv|adjuster|person|human", sec("guardrails") or "", re.I): issues.append("guardrails should say a person approves before anything is created or sent")
    words = len(re.sub(r"\*[^*\n]*\*", "", md).split())
    if words > 500: issues.append(f"too long for one page: {words} words (keep it under 500)")
    return issues

def check_say_no(reply: str) -> dict:
    """Rough check that a reply to 'can it also detect fraud?' has the three parts: a reason, a smaller first step, and a later offer."""
    r = reply.lower()
    said_yes = bool(re.match(r"^\s*(yes|sure|absolutely|of course)\b", r))
    parts = {
        "gives a reason": bool(re.search(r"because|since|the reason|risk|different (data|problem|skills)|would (need|require)|separate", r)),
        "offers a smaller first step": bool(re.search(r"first|start with|instead|for now|focus on|phase one|this release|smaller", r)),
        "offers to revisit later": bool(re.search(r"later|next phase|once|after (we|this|that)|revisit|follow-up|phase two|second release", r)),
        "is not a bare no": len(reply.split()) >= 25 and not said_yes,
    }
    return {"parts": parts, "passed": all(parts.values())}
