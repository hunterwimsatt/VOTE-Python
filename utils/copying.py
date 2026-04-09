from copy import deepcopy
from dataclasses import is_dataclass, replace
from typing import Any, TypeVar

T = TypeVar("T")


def deep_copy(obj: T) -> T:
    return deepcopy(obj)


def copy_instance(obj: T) -> T:
    if is_dataclass(obj):
        return replace(obj)

    cls = obj.__class__
    new_obj = cls.__new__(cls)

    if hasattr(obj, "__dict__"):
        new_obj.__dict__.update(obj.__dict__)

    slots = getattr(cls, "__slots__", ())
    if isinstance(slots, str):
        slots = (slots,)
    for slot in slots:
        if hasattr(obj, slot):
            setattr(new_obj, slot, getattr(obj, slot))

    return new_obj
