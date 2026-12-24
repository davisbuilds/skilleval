"""Shared process assertions for tests that stop real children."""

from __future__ import annotations

import os
import time


def exits(pid: int, *, within: float = 10) -> bool:
    """Return whether ``pid`` disappears before the limit."""
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.02)
    return False
