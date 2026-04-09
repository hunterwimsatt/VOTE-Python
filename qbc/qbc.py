from qbc.core import qbc, qbc_arithmetic, qbc_minus, qbc_opposite, qbc_plus


def qbc_test():
    tests = [
        ("HIGH", "+", "HIGH"),
        ("HIGH", "+", "LOW"),
        ("LOW", "+", "LOW"),
        (1, "+", "HIGH"),
        ("HIGH", "-", "LOW"),
        (1, "-", "LOW"),
    ]
    return [(expr, qbc(expr)) for expr in tests]


__all__ = [
    "qbc",
    "qbc_arithmetic",
    "qbc_plus",
    "qbc_minus",
    "qbc_opposite",
    "qbc_test",
]
