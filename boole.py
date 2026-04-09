from __future__ import annotations

from collections.abc import Callable


BOOLE_LIST = [
    "boole_clr",
    "boole_set",
    "boole_1",
    "boole_2",
    "boole_c1",
    "boole_c2",
    "boole_and",
    "boole_ior",
    "boole_xor",
    "boole_eqv",
    "boole_nand",
    "boole_nor",
    "boole_andc1",
    "boole_andc2",
    "boole_orc1",
    "boole_orc2",
]


def _bitmask(a: int, b: int) -> int:
    width = max(a.bit_length(), b.bit_length(), 1)
    return (1 << width) - 1


def _ops(a: int, b: int) -> dict[str, Callable[[int, int], int]]:
    mask = _bitmask(a, b)
    return {
        "boole_clr": lambda _x, _y: 0,
        "boole_set": lambda _x, _y: mask,
        "boole_1": lambda x, _y: x,
        "boole_2": lambda _x, y: y,
        "boole_c1": lambda x, _y: (~x) & mask,
        "boole_c2": lambda _x, y: (~y) & mask,
        "boole_and": lambda x, y: x & y,
        "boole_ior": lambda x, y: x | y,
        "boole_xor": lambda x, y: x ^ y,
        "boole_eqv": lambda x, y: (~(x ^ y)) & mask,
        "boole_nand": lambda x, y: (~(x & y)) & mask,
        "boole_nor": lambda x, y: (~(x | y)) & mask,
        "boole_andc1": lambda x, y: ((~x) & y) & mask,
        "boole_andc2": lambda x, y: (x & (~y)) & mask,
        "boole_orc1": lambda x, y: ((~x) | y) & mask,
        "boole_orc2": lambda x, y: (x | (~y)) & mask,
    }


def doit(boole_name: str, a: int = 3, b: int = 5) -> int:
    operations = _ops(a, b)
    if boole_name not in operations:
        raise KeyError(f"Unknown boole op: {boole_name}")
    return operations[boole_name](a, b)
