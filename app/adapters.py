"""Adapters hide where policy and claims data live. Swap the URL (env var), not the code: a real client's systems plug in here."""
from __future__ import annotations
import httpx
from abc import ABC, abstractmethod
from .config import get_settings

class SystemError_(Exception): pass
class SystemTimeout(SystemError_): pass
class RateLimited(SystemError_): pass
class NotFound(SystemError_): pass

class PolicySystem(ABC):
    @abstractmethod
    def get_policy(self, policy_number: str) -> dict: ...
    @abstractmethod
    def get_limits(self, policy_number: str) -> dict: ...
    @abstractmethod
    def get_deductible(self, policy_number: str) -> dict: ...

class ClaimsSystem(ABC):
    @abstractmethod
    def create_claim(self, payload: dict, idempotency_key: str | None = None) -> dict: ...
    @abstractmethod
    def get_claim(self, claim_id: str) -> dict: ...

def _request(client: httpx.Client, method: str, url: str, retries: int = 2, **kw):
    """Retry only idempotent calls (GET). Timeouts and 429/5xx become typed errors the caller can handle."""
    import time
    attempts = retries + 1 if method == "GET" else 1
    for i in range(attempts):
        try:
            r = client.request(method, url, **kw)
        except httpx.TimeoutException as e:
            if i == attempts - 1: raise SystemTimeout(f"timeout calling {url}") from e
            time.sleep(0.5 * 2 ** i); continue
        if r.status_code == 404: raise NotFound(url)
        if r.status_code == 429 or r.status_code >= 500:
            if i == attempts - 1: raise RateLimited(f"{r.status_code} from {url}")
            time.sleep(float(r.headers.get("Retry-After", 0.5 * 2 ** i))); continue
        r.raise_for_status(); return r.json()

class HttpPolicySystem(PolicySystem):
    def __init__(self, base_url: str | None = None, timeout: float = 10.0, client: httpx.Client | None = None):
        self.base = (base_url or get_settings().policy_api_url).rstrip("/"); self.c = client or httpx.Client(timeout=timeout)
    def get_policy(self, n): return _request(self.c, "GET", f"{self.base}/policies/{n}")
    def get_limits(self, n): return _request(self.c, "GET", f"{self.base}/policies/{n}/limits")
    def get_deductible(self, n): return _request(self.c, "GET", f"{self.base}/policies/{n}/deductible")

class HttpClaimsSystem(ClaimsSystem):
    def __init__(self, base_url: str | None = None, timeout: float = 10.0, client: httpx.Client | None = None):
        self.base = (base_url or get_settings().claims_api_url).rstrip("/"); self.c = client or httpx.Client(timeout=timeout)
    def create_claim(self, payload, idempotency_key=None):
        h = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        return _request(self.c, "POST", f"{self.base}/claims", json=payload, headers=h)
    def get_claim(self, claim_id): return _request(self.c, "GET", f"{self.base}/claims/{claim_id}")

class InMemoryPolicySystem(PolicySystem):
    """Fake for unit tests."""
    def __init__(self, policies: list[dict]): self.p = {x["policy_number"]: x for x in policies}
    def get_policy(self, n):
        if n not in self.p: raise NotFound(n)
        return self.p[n]
    def get_limits(self, n): p = self.get_policy(n); return {k: v for k, v in p.items() if k.endswith("limit")}
    def get_deductible(self, n): p = self.get_policy(n); return {k: v for k, v in p.items() if "deductible" in k}

class InMemoryClaimsSystem(ClaimsSystem):
    def __init__(self): self.claims, self.idem = {}, {}
    def create_claim(self, payload, idempotency_key=None):
        if idempotency_key in self.idem: return self.claims[self.idem[idempotency_key]]
        cid = f"CLM-TEST-{len(self.claims)+1:05d}"; self.claims[cid] = {"claim_id": cid, **payload, "status": "open"}
        if idempotency_key: self.idem[idempotency_key] = cid
        return self.claims[cid]
    def get_claim(self, cid):
        if cid not in self.claims: raise NotFound(cid)
        return self.claims[cid]

def in_process_systems():
    """Policy and claims adapters that talk to the mock FastAPI routers in-process (used by the all-in-one app and tests)."""
    from fastapi.testclient import TestClient
    from mock_systems.server import app
    tc = TestClient(app)
    return HttpPolicySystem("/mock/policy", client=tc), HttpClaimsSystem("/mock/claims", client=tc)
