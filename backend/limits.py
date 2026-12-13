"""Rate limiting shared by the API routes."""

import os
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

from slowapi import Limiter
from slowapi.util import get_remote_address

RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() != "false"

limiter = Limiter(key_func=get_remote_address, enabled=RATE_LIMIT_ENABLED)

P = ParamSpec("P")
R = TypeVar("R")


def rate_limit(value: str) -> "Callable[[Callable[P, R]], Callable[P, R]]":
    """Apply one slowapi limit to a route."""
    decorator: Any = limiter.limit(value)  # pyright: ignore
    return decorator
