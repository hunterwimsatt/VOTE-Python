import unittest


ROMAN_PAIRS = (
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
)


def int_to_roman(value: int) -> str:
    if value <= 0:
        raise ValueError("Roman numerals are defined for positive integers")
    result: list[str] = []
    remainder = value
    for number, numeral in ROMAN_PAIRS:
        while remainder >= number:
            result.append(numeral)
            remainder -= number
    return "".join(result)


def romans(limit: int, digits: int) -> list[str]:
    if limit < 1:
        return []
    result: list[str] = []
    count = 1
    while count <= limit:
        numeral = int_to_roman(count)
        if len(numeral) == digits:
            result.insert(0, numeral)
        count += 1
    return result


class TestRomans(unittest.TestCase):
    def test_single_digit_romans(self) -> None:
        self.assertEqual(romans(10, 1), ["X", "V", "I"])

    def test_two_digit_romans(self) -> None:
        self.assertEqual(romans(12, 2), ["XI", "IX", "VI", "IV", "II"])


if __name__ == "__main__":
    unittest.main()
