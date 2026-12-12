"""Wires adapters from env vars. A real client's systems are swapped in by changing POLICY_API_URL and CLAIMS_API_URL."""
import os
from functools import lru_cache
from app.adapters import HttpPolicySystem, HttpClaimsSystem, in_process_systems

@lru_cache
def systems():
    if os.environ.get("USE_INPROCESS_MOCKS", "1") == "1" and not os.environ.get("POLICY_API_URL"):
        return in_process_systems()
    return HttpPolicySystem(), HttpClaimsSystem()
