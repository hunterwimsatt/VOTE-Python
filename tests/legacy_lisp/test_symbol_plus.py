import unittest


SYMBOL_TO_INTEGER = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

INTEGER_TO_SYMBOL = {value: key for key, value in SYMBOL_TO_INTEGER.items()}


def symbol_to_integer(symbol: str) -> int | None:
    return SYMBOL_TO_INTEGER.get(symbol)


def integer_to_symbol(value: int) -> str | None:
    return INTEGER_TO_SYMBOL.get(value)


def plus(x: int | str, y: int | str) -> int | str | None:
    if isinstance(x, int) and isinstance(y, int):
        return x + y
    if isinstance(x, str) and isinstance(y, str):
        left = symbol_to_integer(x)
        right = symbol_to_integer(y)
        if left is None or right is None:
            return None
        return integer_to_symbol(left + right)
    return None


class TestSymbolPlus(unittest.TestCase):
    def test_integer_plus(self) -> None:
        self.assertEqual(plus(2, 3), 5)

    def test_symbol_plus(self) -> None:
        self.assertEqual(plus("two", "three"), "five")
        self.assertEqual(plus("six", "five"), None)

    def test_unknown_symbol(self) -> None:
        self.assertEqual(plus("eleven", "one"), None)


if __name__ == "__main__":
    unittest.main()
