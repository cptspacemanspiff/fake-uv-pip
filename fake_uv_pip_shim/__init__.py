from __future__ import annotations

import os
import sys


def install() -> None:
    shadow_path = os.path.join(os.path.dirname(__file__), "_shadow")
    if shadow_path not in sys.path:
        sys.path.insert(0, shadow_path)
