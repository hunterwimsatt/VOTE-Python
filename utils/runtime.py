from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def run_timed(func: Callable[..., T], *args, **kwargs) -> tuple[T, float]:
    start = time.perf_counter()
    result = func(*args, **kwargs)
    finish = time.perf_counter()
    return result, finish - start
