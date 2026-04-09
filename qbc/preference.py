def isa_polarity(value):
    return str(value).upper() in {"HIGH", "LOW"}


def isa_importance(value):
    return str(value).upper() in {"A", "B", "C", "D"}


__all__ = ["isa_polarity", "isa_importance"]
