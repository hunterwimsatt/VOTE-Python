from __future__ import annotations

import cmath
import math


TWO_PI = 2 * math.pi
PI_OVER_2 = math.pi / 2
PI_OVER_4 = math.pi / 4


def sin_degree(x: float) -> float:
    return math.sin(math.radians(x))


def trig_test(fn) -> dict[str, float]:
    return {
        "0": fn(0),
        "pi/4": fn(PI_OVER_4),
        "pi/2": fn(PI_OVER_2),
        "pi": fn(math.pi),
        "2pi": fn(TWO_PI),
    }


def secant(n: float) -> float:
    return 1 / math.cos(n)


def cosecant(n: float) -> float:
    return 1 / math.sin(n)


def cotangent(n: float) -> float:
    return 1 / math.tan(n)


def isin(x: float) -> float:
    return math.atan(x / math.sqrt((-x * x) + 1))


def arc_sin(x: float):
    i = complex(0, 1)
    return (-i) * cmath.log((i * x) + cmath.sqrt(1 - (x * x)))


def arc_cosine(x: float):
    i = complex(0, 1)
    return (-i) * cmath.log(x + (i * cmath.sqrt(1 - (x * x))))


def hyp_sine(x: float) -> float:
    return (math.exp(x) - math.exp(-x)) / 2


def hyp_cosine(x: float) -> float:
    return (math.exp(x) + math.exp(-x)) / 2


def hyp_tangent(x: float) -> float:
    return (math.exp(x) - math.exp(-x)) / (math.exp(x) + math.exp(-x))
