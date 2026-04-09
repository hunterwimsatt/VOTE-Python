from __future__ import annotations

from typing import Any, Dict

from qbc.models import Agent, Preference, Quantity


IMPORTANCE_ORDER = {"A": 4, "B": 3, "C": 2, "D": 1}


def qbc_opposite(side):
    side = str(side).upper()
    if side == "LOW":
        return "HIGH"
    if side == "HIGH":
        return "LOW"
    return None


def _importance(value):
    return IMPORTANCE_ORDER.get(str(value or "").upper(), 0)


def prefer_more_important(left, right):
    left_pref = left if isinstance(left, Preference) else None
    right_pref = right if isinstance(right, Preference) else None
    if left_pref and right_pref:
        if _importance(left_pref.importance) > _importance(right_pref.importance):
            return left_pref
        if _importance(right_pref.importance) > _importance(left_pref.importance):
            return right_pref
        return None
    if right_pref:
        return right_pref
    return None


def qbc_plus(left, right):
    if left == right:
        return left
    if isinstance(left, (int, float)):
        return right
    if isinstance(right, (int, float)):
        return left
    pref = prefer_more_important(left, right)
    if pref is not None:
        return pref
    return "*?*"


def qbc_minus(left, right):
    if isinstance(left, (int, float)):
        return qbc_opposite(get_preference_polarity(right))
    if isinstance(right, (int, float)):
        return left
    pref = prefer_more_important(left, right)
    if pref is not None:
        return pref
    if left == right:
        return "*?*"
    return left


def qbc_arithmetic(left, operator, right):
    operator = str(operator)
    if operator in {"*", "+"}:
        return qbc_plus(left, right)
    if operator in {"-", "/"}:
        return qbc_minus(left, right)
    return None


def infer_norm(quantity_or_formula, quantity_index: Dict[str, Quantity]):
    if isinstance(quantity_or_formula, str):
        text = quantity_or_formula.upper()
        if text in {"HIGH", "LOW"}:
            return text
        quant = quantity_index.get(text)
        if not quant:
            return None
        if quant.norm:
            return str(quant.norm).upper()
        if quant.formula:
            return infer_norm_from_formula(quant.formula, quantity_index)
        return None

    if isinstance(quantity_or_formula, list):
        return infer_norm_from_formula(quantity_or_formula, quantity_index)
    return None


def infer_norm_from_formula(formula, quantity_index: Dict[str, Quantity]):
    if not isinstance(formula, list):
        return infer_norm(formula, quantity_index)
    if len(formula) != 3:
        return None
    left, operator, right = formula
    return qbc_arithmetic(infer_norm(left, quantity_index), operator, infer_norm(right, quantity_index))


def get_preference(agent: Agent, quantity: Quantity | str, quantity_index: Dict[str, Quantity]):
    quantity_symbol = quantity.symbol if isinstance(quantity, Quantity) else str(quantity).upper()
    for preference in agent.preferences:
        if str(preference.issue).upper() == quantity_symbol:
            return preference
    return infer_preference_from_formula(agent, quantity_symbol, quantity_index)


def infer_preference_from_formula(agent: Agent, quantity_symbol: str, quantity_index: Dict[str, Quantity]):
    quant = quantity_index.get(str(quantity_symbol).upper())
    if not quant:
        return None
    formula = quant.formula
    if not formula:
        norm = infer_norm(quant.symbol, quantity_index)
        if not norm:
            return None
        return Preference(issue=quant.symbol, polarity=norm, importance=quant.importance or "C", source=agent.symbol, source_db="AGENT")

    if isinstance(formula, str):
        return get_preference(agent, formula, quantity_index)

    if isinstance(formula, list) and len(formula) == 3:
        left, operator, right = formula
        left_pref = get_preference(agent, left, quantity_index)
        right_pref = get_preference(agent, right, quantity_index)
        result = qbc_arithmetic(left_pref, operator, right_pref)
        if isinstance(result, Preference):
            return result
        if isinstance(result, str) and result in {"HIGH", "LOW"}:
            return Preference(issue=quant.symbol, polarity=result, importance=quant.importance or "C", source=agent.symbol, source_db="AGENT")
    return None


def get_preference_polarity(value: Any):
    if isinstance(value, Preference):
        return str(value.polarity).upper()
    return str(value).upper() if value is not None else None


def get_preference_importance(value: Any):
    if isinstance(value, Preference):
        return str(value.importance).upper()
    return None


def qbc(expression):
    if not isinstance(expression, (list, tuple)) or len(expression) != 3:
        return None
    return qbc_arithmetic(expression[0], expression[1], expression[2])
