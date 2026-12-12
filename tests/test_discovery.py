import pathlib
from evals.discovery import parse_transcript, score_interview, check_scope, check_say_no

ROOT = pathlib.Path(__file__).parent.parent

def _score(name):
    return score_interview(parse_transcript((ROOT / "data/interviews" / name).read_text()))

def test_bad_interview_scores_low_and_good_scores_high():
    bad, good = _score("bad_interview.md"), _score("good_interview.md")
    assert bad["score"] <= 3, bad
    assert good["score"] >= 9, good
    assert good["criteria"]["show me the last time"]["points"] == 2
    assert bad["criteria"]["no early pitch"]["points"] == 0

def test_demo_transcripts_do_not_spoil_the_hidden_worries():
    # lecture 4.3 demos must leave John's three hidden worries for the learner to find in 4.4
    assert not any(_score("good_interview.md")["worries_uncovered"].values())
    assert not any(_score("bad_interview.md")["worries_uncovered"].values())

def test_worry_detector_finds_them_in_a_practice_session():
    t = parse_transcript("FDE: Tell me about a time a tool let you down.\nJohn: It sounded sure and it was wrong.\nFDE: What if a claim is wrong?\n"
                         "John: My name is on it, I get blamed.\nFDE: What annoys you most?\nJohn: Typing the same details again.")
    assert all(score_interview(t)["worries_uncovered"].values())

def test_parse_joins_continuation_lines():
    t = parse_transcript("FDE: first\nsecond line\nJohn: ok")
    assert t == [("FDE", "first second line"), ("John", "ok")]

GOOD_SCOPE = """# Scope
## 1. The problem
New claims wait up to 3 days for a first call, and adjusters spend 45 minutes on each one.
## 2. Success metric
Time to first contact. Baseline: up to 3 days at busy times. Target: within 24 hours for 95% of new claims by end of quarter. Measured from the claim timestamp in the claims system and reported weekly.
## 3. In scope (first release)
Read the email, check coverage with a cited clause, sort fast-track or adjuster review, draft the letter.
## 4. Out of scope
Fraud detection: a different problem with different data and a different team. Settling or paying claims.
## 5. Guardrails
An adjuster approves before any claim is created or any letter is sent.
## 6. Open questions
Confirm the 24 hour target with Dana and the data source with Tom.
"""

def test_scope_checker_accepts_good_and_rejects_gaps():
    assert check_scope(GOOD_SCOPE) == []
    issues = check_scope(GOOD_SCOPE.replace("Fraud detection", "Nothing").replace("fraud", "x"))
    assert any("fraud" in i for i in issues)
    assert any("missing section" in i for i in check_scope("# Scope\n## 1. The problem\nsomething here that is long enough"))

def test_say_no_checker():
    good = ("That's a fair question and it matters to the board. I'd suggest we start with first contact time because fraud needs different data "
            "and a separate team. Once the first release is stable we can revisit it as a second phase.")
    assert check_say_no(good)["passed"]
    assert not check_say_no("No.")["passed"]
    assert not check_say_no("Sure, absolutely, we can add fraud detection too, no problem at all, it's just another step to build in.")["passed"]
