from __future__ import annotations

from typing import Any


def to_symbol(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip().lower().replace(" ", "-")
    return value


def read_string_to_list(input_string: str | None) -> list[str]:
    if not input_string:
        return []
    normalized = input_string.replace(",", " ")
    return [token for token in normalized.split() if token]


def string_list_to_string(items: list[str]) -> str:
    if not items:
        return " "
    return " " + " ".join(items) + " "


def to_string(value: Any) -> str:
    return str(value)
