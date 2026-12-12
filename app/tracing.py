"""Thin wrapper over Langfuse's @observe so the app works with or without Langfuse keys."""
import os
from .config import get_settings

def _enabled():
    s = get_settings(); return bool(s.langfuse_public_key and s.langfuse_secret_key)

def observe(name=None, **kw):
    if _enabled():
        os.environ.setdefault("LANGFUSE_PUBLIC_KEY", get_settings().langfuse_public_key)
        os.environ.setdefault("LANGFUSE_SECRET_KEY", get_settings().langfuse_secret_key)
        os.environ.setdefault("LANGFUSE_HOST", get_settings().langfuse_host)
        try:
            from langfuse import observe as _obs
            return _obs(name=name, **kw)
        except Exception: pass
    def deco(f): return f
    return deco

def current_trace_id():
    if not _enabled(): return None
    try:
        from langfuse import get_client
        return get_client().get_current_trace_id()
    except Exception: return None

def update_trace(**kw):
    if not _enabled(): return
    try:
        from langfuse import get_client
        get_client().update_current_trace(**kw)
    except Exception: pass

def score(trace_id, name, value, comment=None):
    if not _enabled() or not trace_id: return False
    try:
        from langfuse import get_client
        get_client().create_score(trace_id=trace_id, name=name, value=value, comment=comment, data_type="NUMERIC")
        return True
    except Exception: return False
