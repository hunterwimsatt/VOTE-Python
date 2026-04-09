from collections.abc import Callable, Iterable
from copy import deepcopy
from typing import Any, TypeVar

T = TypeVar("T")
U = TypeVar("U")


def string_append(*parts: Any) -> str:
    return "".join(str(part) for part in parts)


def filter_out(items: Iterable[T], predicate: Callable[[T], bool]) -> list[T]:
    return [item for item in items if not predicate(item)]


def collect(items: Iterable[T], predicate: Callable[[T], bool]) -> list[T]:
    return [item for item in items if predicate(item)]


def mappend(proc: Callable[[T], Iterable[U]], items: Iterable[T]) -> list[U]:
    result: list[U] = []
    for item in items:
        result.extend(proc(item))
    return result


def flatten(tree: Any) -> list[Any]:
    if tree is None:
        return []
    if isinstance(tree, (str, bytes)):
        return [tree]
    if isinstance(tree, Iterable):
        result: list[Any] = []
        for item in tree:
            result.extend(flatten(item))
        return result
    return [tree]


def msort(items: list[T], *, key: Callable[[T], Any] | None = None) -> list[T]:
    copied = deepcopy(items)
    return sorted(copied, key=key)
