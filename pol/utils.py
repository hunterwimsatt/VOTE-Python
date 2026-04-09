from collections import Counter


VALID_SIDES = {"FOR", "AGN", "PRO", "CON"}
IMPORTANCE_ORDER = {"A": 3, "B": 2, "C": 1}


def isa_side(side):
    return str(side).upper() in VALID_SIDES


def other_side(side):
    side = str(side).upper()
    mapping = {"FOR": "AGN", "AGN": "FOR", "PRO": "CON", "CON": "PRO"}
    return mapping.get(side)


def isa_importance(importance):
    return str(importance).upper() in IMPORTANCE_ORDER


def gte_important(imp1, imp2):
    return IMPORTANCE_ORDER.get(str(imp1).upper(), 0) >= IMPORTANCE_ORDER.get(str(imp2).upper(), 0)


def gt_important(imp1, imp2):
    return IMPORTANCE_ORDER.get(str(imp1).upper(), 0) > IMPORTANCE_ORDER.get(str(imp2).upper(), 0)


def lt_important(imp1, imp2):
    return IMPORTANCE_ORDER.get(str(imp1).upper(), 0) < IMPORTANCE_ORDER.get(str(imp2).upper(), 0)


def most_important(importance):
    return str(importance).upper() == "A"


def opposite_result(result):
    return other_side(result)


def lastchar(text):
    if not text:
        return ""
    return str(text)[-1]


def string_reverse(text):
    return str(text)[::-1]


def keep_duplicates(values):
    counts = Counter(values)
    return [v for v in values if counts[v] > 1]
