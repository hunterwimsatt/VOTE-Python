from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .io_utils import read_string_to_list


@dataclass
class MyTable:
    name: str | None = None
    table: dict[Any, list[Any]] = field(default_factory=dict)

    def entry(self, key: Any) -> list[Any] | None:
        return self.table.get(key)

    def set_entry(self, key: Any, value: list[Any]) -> None:
        self.table[key] = value

    def walk(self):
        return self.table.items()


def _iter_keys(keys: Any):
    if keys is None:
        return []
    if isinstance(keys, str):
        return read_string_to_list(keys)
    if isinstance(keys, (list, tuple, set)):
        result: list[Any] = []
        for item in keys:
            result.extend(_iter_keys(item))
        return result
    return [keys]


def table_intern(
    table: dict[Any, list[Any]],
    keys: Any,
    value: Any,
    stop_table: dict[Any, Any] | None = None,
) -> None:
    for key in _iter_keys(keys):
        if stop_table and key in stop_table:
            continue
        values = table.setdefault(key, [])
        if value not in values:
            values.append(value)


def table_unintern(
    table: dict[Any, list[Any]],
    keys: Any,
    value: Any,
    stop_table: dict[Any, Any] | None = None,
) -> None:
    for key in _iter_keys(keys):
        if stop_table and key in stop_table:
            continue
        values = table.get(key)
        if not values:
            continue
        table[key] = [item for item in values if item != value]
