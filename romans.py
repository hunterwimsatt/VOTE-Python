from __future__ import annotations


def _to_roman(value: int) -> str:
    pairs = [
        (1000, "M"),
        (900, "CM"),
        (500, "D"),
        (400, "CD"),
        (100, "C"),
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    ]
    result: list[str] = []
    remaining = value
    for number, glyph in pairs:
        while remaining >= number:
            result.append(glyph)
            remaining -= number
    return "".join(result)


def romans(limit: int, n: int) -> list[str]:
    result: list[str] = []
    for count in range(1, limit + 1):
        numeral = _to_roman(count)
        if len(numeral) == n:
            result.insert(0, numeral)
    return result
