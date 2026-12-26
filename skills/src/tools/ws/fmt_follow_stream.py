"""
WebSocket formatter: /notification_stream/${uid}

Pushes on this topic have the same envelope as /notification_stream
(inner type = "follow"), so formatting is shared with fmt_notification_stream.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from tools.ws.fmt_notification_stream import format_notification_stream_msg
from typing import Optional


def format_follow_stream_msg(
    msg: dict,
    native_prices: Optional[dict] = None,
) -> Optional[dict]:
    """Returns a formatted token+trades dict (same shape as get_follow_tx items), or None."""
    return format_notification_stream_msg(msg, native_prices)
