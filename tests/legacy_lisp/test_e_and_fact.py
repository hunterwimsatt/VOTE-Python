import math
import unittest


def fact(n: int) -> int:
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return 1
    return n * fact(n - 1)


def e_series(n: int) -> float:
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return 1.0
    return (1.0 / fact(n)) + e_series(n - 1)


class TestEAndFact(unittest.TestCase):
    def test_fact(self) -> None:
        self.assertEqual(fact(0), 1)
        self.assertEqual(fact(6), 720)

    def test_e_series(self) -> None:
        approximation = e_series(10)
        self.assertAlmostEqual(approximation, math.e, places=5)


if __name__ == "__main__":
    unittest.main()
