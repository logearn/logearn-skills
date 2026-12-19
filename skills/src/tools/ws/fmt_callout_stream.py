"""
WebSocket formatter: logearn_callouts

Received message format:
    {"type": "data", "data": "<envelope json string>", "timestamp": <ms>}
    envelope = {"entity": None | "own_callout" | "dex_token", "op": "created", "id": ..., "data": {...}}

Current implementation: parse the envelope and return (kind, data); full formatting in the next release.
"""

import json
from typing import Optional, Tuple


def format_callout_stream_msg(msg: dict) -> Optional[Tuple[str, dict]]:
    raw = (msg or {}).get('data')
    try:
        env = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return None
    if not isinstance(env, dict) or not isinstance(env.get('data'), dict):
        return None
    if env.get('entity') == 'dex_token' or env.get('event') == 'dex_token.action':
        return 'dex_action', env['data']
    if env.get('op') not in (None, 'created'):
        return None
    return ('own_callout' if env.get('entity') == 'own_callout' else 'external_callout'), env['data']
