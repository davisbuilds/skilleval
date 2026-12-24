"""Shared process assertions for tests that stop real children."""

from __future__ import annotations

import subprocess
import time


def exits(pid: int, *, within: float = 10) -> bool:
    """Return whether ``pid`` terminates before the limit, even if nothing has reaped it."""
    command = ["ps", "-o", "stat=", "-p", str(pid)]
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        state = subprocess.run(command, capture_output=True, text=True).stdout.strip()
        if not state or state.startswith("Z"):
            return True
        time.sleep(0.02)
    return False
