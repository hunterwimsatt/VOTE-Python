from __future__ import annotations

from typing import Any


class _ObjectHashRegistry:
    def __init__(self) -> None:
        self._counter = 0
        self._obj_to_hash: dict[int, int] = {}
        self._hash_to_obj: dict[int, Any] = {}

    def object_hash(self, obj: Any) -> int:
        key = id(obj)
        if key in self._obj_to_hash:
            return self._obj_to_hash[key]
        hashed = self._counter
        self._counter += 1
        self._obj_to_hash[key] = hashed
        self._hash_to_obj[hashed] = obj
        return hashed

    def object_unhash(self, hashed: int) -> Any:
        return self._hash_to_obj.get(hashed)


_REGISTRY = _ObjectHashRegistry()


def object_hash(obj: Any) -> int:
    return _REGISTRY.object_hash(obj)


def object_unhash(hashed: int) -> Any:
    return _REGISTRY.object_unhash(hashed)
