"""
Safe mode state store
Replace with Redis / Cosmos later
"""

_SAFE_MODE = {}

def is_safe_mode_enabled(domain: str) -> bool:
    return _SAFE_MODE.get(domain, False)

def enable_safe_mode(domain: str):
    _SAFE_MODE[domain] = True

