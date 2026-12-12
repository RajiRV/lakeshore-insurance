"""Run the mock systems on their own:  uvicorn mock_systems.server:app --port 8001
(In the deployed app they are mounted inside the main FastAPI app under /mock/policy and /mock/claims.)"""
from fastapi import FastAPI
from . import policy_api, claims_api
app = FastAPI(title="Lakeshore mock systems")
app.include_router(policy_api.router, prefix="/mock/policy")
app.include_router(claims_api.router, prefix="/mock/claims")
