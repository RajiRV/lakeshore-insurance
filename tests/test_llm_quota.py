from app import llm

class _R:  # minimal stand-ins for an SDK error with a JSON-array body, as Google returns it
    def __init__(self, text): self.text = text; self.status_code = 429
class _E(Exception):
    def __init__(self, text): super().__init__("Error code: 429"); self.response = _R(text); self.status_code = 429

def test_daily_quota_detected_from_response_body():
    e = _E('[{"error": {"message": "Quota exceeded ... Generate content requests per day limit exceeded on Free Tier."}}]')
    assert llm._daily_quota(e)

def test_per_minute_limit_is_not_treated_as_daily():
    assert not llm._daily_quota(_E('[{"error": {"message": "Quota exceeded for metric ... requests per minute"}}]'))
