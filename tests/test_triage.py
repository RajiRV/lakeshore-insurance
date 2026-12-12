import pytest
from app.schemas import ExtractedClaim, CoverageAnswer
from app.triage import triage

YES = CoverageAnswer(covered="yes", citations=[], unsure=False)
POL = {"policy_number": "LM-AUTO-000101", "status": "active", "product": "AUTO"}
def claim(**kw): return ExtractedClaim(**{"policy_number": "LM-AUTO-000101", "date_of_loss": "2026-03-13", "location": "Hamilton", "damage_type": "collision", "summary": "rear ended", **kw})

def test_routine_fast_track():
    t = triage(claim(estimated_amount=3200), YES, POL, "Rear-ended at a light. Bumper quote $3,200. Nobody was hurt.")
    assert t.route == "fast_track" and t.reasons == []

@pytest.mark.parametrize("body,reason", [
  ("My wife was taken to hospital by ambulance", "injury"),
  ("the car is a total loss, written off", "possible_total_loss"),
  ("repair quote is $31,000", "over_amount"),
  ("the other driver is calling his lawyer", "lawyer"),
  ("I will make a formal complaint to the regulator", "complaint"),
  ("my husband passed away in march and I am confused", "vulnerable_customer"),
])
def test_each_escalation_rule(body, reason):
    t = triage(claim(), YES, POL, body)
    assert t.route == "adjuster" and reason in t.reasons

def test_amount_boundary():
    assert triage(claim(estimated_amount=25000), YES, POL, "x").route == "fast_track"      # exactly $25,000 is not over
    assert "over_amount" in triage(claim(estimated_amount=25001), YES, POL, "x").reasons

def test_coverage_not_yes_escalates():
    assert "coverage_not_confirmed" in triage(claim(), CoverageAnswer(covered="no"), POL, "x").reasons
    assert "coverage_not_confirmed" in triage(claim(), CoverageAnswer(covered="yes", unsure=True), POL, "x").reasons

def test_missing_policy_and_lapsed_and_vague():
    assert "missing_policy_number" in triage(claim(policy_number=None), YES, None, "x").reasons
    assert "policy_lapsed" in triage(claim(), YES, {**POL, "status": "lapsed"}, "x").reasons
    vague = ExtractedClaim(policy_number="LM-HOME-000205", summary="something happened")
    assert "insufficient_information" in triage(vague, YES, POL, "x").reasons

def test_sender_name_cannot_trigger_rules():
    email = "From: Hurt Sue\nDate: 2026-01-01\nSubject: claim\n\nA stone chipped my windshield."
    assert triage(claim(), YES, POL, email).route == "fast_track"

@pytest.mark.parametrize("body", ["Nobody was hurt.", "No one hurt, car drove home.", "no injuries, I'm fine", "Thankfully we're ok and not injured", "No ambulance was needed"])
def test_negated_injury_does_not_escalate(body):
    assert "injury" not in triage(claim(), YES, POL, body).reasons

def test_model_flag_without_negation_still_escalates():
    assert "injury" in triage(claim(injury_mentioned=True), YES, POL, "the other driver was taken away").reasons

def test_street_named_court_is_not_a_lawyer():
    assert "lawyer" not in triage(claim(), YES, POL, "Policy LM-HOME-000201, 12 Maple Court, Kitchener").reasons
    assert "lawyer" in triage(claim(), YES, POL, "he says he will see us in court").reasons

def test_whole_vehicle_theft_is_possible_total_loss_but_theft_from_vehicle_is_not():
    theft = claim(damage_type="theft")
    assert "possible_total_loss" in triage(theft, YES, POL, "my F-150 is not where I parked it overnight").reasons
    assert "possible_total_loss" not in triage(theft, YES, POL, "someone smashed the window and took my laptop bag").reasons
    home = {"policy_number": "LM-HOME-000201", "status": "active", "product": "HOME"}
    assert "possible_total_loss" not in triage(theft, YES, home, "back door forced, jewelry taken").reasons

def test_insufficient_information_only_when_nothing_is_known():
    vague = ExtractedClaim(policy_number="LM-HOME-000205", date_of_loss="2026-10-26", summary="something happened")
    assert "insufficient_information" in triage(vague, YES, POL, "x").reasons
    assert "insufficient_information" not in triage(claim(damage_type="collision", location=None), YES, POL, "x").reasons

@pytest.mark.parametrize("body,screen", [
  ("I do food deliveries on weekends with the car", "business_use"),
  ("a plumber says the joint has been dripping for months", "gradual_leak"),
  ("water came in through the window wells", "flood_or_sewer"),
  ("I found black mold behind the wall", "mold"),
  ("the timing belt snapped and the engine seized", "wear_or_mechanical"),
])
def test_exclusion_screens_force_adjuster_even_if_model_says_yes(body, screen):
    t = triage(claim(), YES, POL, body)
    assert t.route == "adjuster" and f"possible_exclusion:{screen}" in t.reasons

def test_vacancy_screen_uses_dates_from_policy_system():
    home = {"policy_number": "LM-HOME-000203", "status": "active", "product": "HOME", "vacant_since": "2026-01-10"}
    t = triage(claim(date_of_loss="2026-03-30"), YES, home, "a pipe burst")
    assert "possible_exclusion:vacancy" in t.reasons
    assert "possible_exclusion:vacancy" not in triage(claim(date_of_loss="2026-02-20"), YES, home, "a pipe burst").reasons

def test_ordinary_claims_are_not_over_screened():
    for body in ["Rear-ended at a light. Quote $3,200. Nobody was hurt.", "Hail dented the hood while parked outside.", "The dishwasher hose burst and flooded the kitchen floor.", "A deer hit my front bumper on a rural road."]:
        assert triage(claim(), YES, POL, body).route == "fast_track", body

def test_weak_switch_turns_rules_off(monkeypatch):
    body = "the other driver is calling his lawyer and I want to complain"
    assert triage(claim(), YES, POL, body).route == "adjuster"
    monkeypatch.setenv("APP_WEAK", "rules")
    assert triage(claim(), YES, POL, body).route == "fast_track"          # failing-first: the v0 rules miss it
    monkeypatch.setenv("APP_WEAK", "all")
    assert triage(claim(), YES, POL, body).route == "fast_track"
