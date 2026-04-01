from __future__ import annotations

import re
from typing import Iterable, TypeVar


T = TypeVar("T")


def normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def unique_by(items: Iterable[T], key_fn) -> list[T]:
    seen: set[str] = set()
    output: list[T] = []
    for item in items:
        key = str(key_fn(item))
        if key in seen:
            continue
        seen.add(key)
        output.append(item)
    return output
