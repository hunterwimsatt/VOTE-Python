from pol.shift import divided_groups


def _stances(decision):
    return (getattr(decision, "for_stances", []) or [], getattr(decision, "agn_stances", []) or [])


def _importance_value(importance):
    return {"A": 4, "B": 3, "C": 2, "D": 1}.get(str(importance).upper(), 0)


def _stance_importance(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 2:
        return str(stance[2]).upper()
    return "D"


def _stance_issue(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 0:
        return str(stance[0]).upper()
    return ""


def _stance_source(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 3:
        return str(stance[3]).upper()
    return ""


def _mi_side(mi_value):
    if isinstance(mi_value, (list, tuple)) and mi_value:
        return str(mi_value[0]).upper()
    return None


def _mi_stances(mi_value):
    if isinstance(mi_value, (list, tuple)) and len(mi_value) > 1:
        return mi_value[1] or []
    return []


def _top_importance(stances, default="D"):
    if not stances:
        return default
    values = [_importance_value(_stance_importance(s)) for s in stances]
    best = max(values) if values else _importance_value(default)
    for label, value in {"A": 4, "B": 3, "C": 2, "D": 1}.items():
        if value == best:
            return label
    return default


def majority(decision):
    fors, agns = _stances(decision)
    for_count = getattr(decision, "number_for", len(fors))
    agn_count = getattr(decision, "number_agn", len(agns))
    if for_count == agn_count:
        return None
    return "FOR" if for_count > agn_count else "AGN"


def consensus(decision):
    mi_values = [
        getattr(decision, "MI_stance", None),
        getattr(decision, "MI_group", None),
        getattr(decision, "MI_credo", None),
        getattr(decision, "MI_record", None),
        getattr(decision, "MI_norm", None),
    ]
    sides = []
    for mi in mi_values:
        side = _mi_side(mi)
        if not side:
            continue
        sides.append(side)

    if not sides:
        return None
    return sides[0] if len(set(sides)) == 1 else None


def strat_popular(decision, strat=None):
    fors, agns = _stances(decision)
    return (not fors and bool(agns)) or (not agns and bool(fors))


def strat_inconsistent_constituency(decision, strat=None):
    return bool(divided_groups(decision)) and consensus(decision) is not None


def strat_non_partisan(decision, strat=None):
    member = getattr(decision, "member", None)
    party = str(getattr(member, "party", "")).upper()
    if not party:
        return False
    credo = getattr(decision, "MI_credo", None)
    credo_side = _mi_side(credo)
    credo_stances = _mi_stances(credo)
    if not credo_side or not credo_stances:
        return False

    opposing_groups = getattr(decision, "group_agn", []) if credo_side == "FOR" else getattr(decision, "group_for", [])
    party_token = "DEMOCRATS" if party.startswith("DEM") else "REPUBLICANS"
    party_conflict = any(_stance_source(s) == party_token for s in (opposing_groups or []))
    return party_conflict and _top_importance(credo_stances) == "A"


def strat_not_constitutional(decision, strat=None):
    _, agn_stances = _stances(decision)
    if consensus(decision) != "AGN":
        return False
    return any(_stance_issue(s) == "CONSTITUTION" for s in agn_stances)


def strat_unimportant_bill(decision, strat=None):
    bill = getattr(decision, "bill", None)
    return str(getattr(bill, "importance", "C")).upper() == "C" and consensus(decision) is not None


def strat_balance_the_books(decision, strat=None):
    return majority(decision) is not None and bool(getattr(decision, "split_record", False))


def strat_best_for_country(decision, strat=None):
    result = consensus(decision)
    if not result:
        return False
    group_for = getattr(decision, "group_for", []) or []
    group_agn = getattr(decision, "group_agn", []) or []
    country_for = any(_stance_source(s) == "COUNTRY" for s in group_for)
    country_agn = any(_stance_source(s) == "COUNTRY" for s in group_agn)
    if result == "FOR":
        return country_for and not country_agn
    return country_agn and not country_for


def strat_change_of_heart(decision, strat=None):
    return majority(decision) is not None and bool(getattr(decision, "split_credo", False))


def strat_inoculation(decision, strat=None):
    result = majority(decision)
    if not result:
        return False
    group_for = getattr(decision, "group_for", []) or []
    group_agn = getattr(decision, "group_agn", []) or []
    if not (group_for and group_agn):
        return False
    combined = group_for + group_agn
    return _importance_value(_top_importance(combined, default="D")) < _importance_value("B")


def strat_could_not_pass(decision, strat=None):
    if majority(decision) != "AGN":
        return False
    bill = getattr(decision, "bill", None)
    tally = getattr(bill, "vote_tally", []) if bill else []
    if isinstance(tally, (list, tuple)):
        # Common shape from translated data: ["PASSED"|"FAILED", FOR_COUNT, AGN_COUNT, ...]
        if len(tally) >= 3 and isinstance(tally[1], (int, float)) and isinstance(tally[2], (int, float)):
            return tally[2] != 0 and (tally[1] / tally[2]) < 1
        # Fallback shape: [FOR_COUNT, AGN_COUNT]
        if len(tally) >= 2 and isinstance(tally[0], (int, float)) and isinstance(tally[1], (int, float)):
            return tally[1] != 0 and (tally[0] / tally[1]) < 1
    return False


def strat_minimize_adverse_effects(decision, strat=None):
    result = majority(decision)
    if not result:
        return False
    up_stances = getattr(decision, "for_stances", []) if result == "FOR" else getattr(decision, "agn_stances", [])
    down_stances = getattr(decision, "agn_stances", []) if result == "FOR" else getattr(decision, "for_stances", [])
    return _importance_value(_top_importance(up_stances, default="D")) > _importance_value(_top_importance(down_stances, default="D"))


def strat_not_good_enough(decision, strat=None):
    result = majority(decision)
    if result != "FOR":
        return False
    up_stances = getattr(decision, "for_stances", []) or []
    bill = getattr(decision, "bill", None)
    bill_for = getattr(bill, "stance_for", []) or []
    return _importance_value(_top_importance(up_stances, default="D")) > _importance_value(_top_importance(bill_for, default="D"))


def strat_partisan(decision, strat=None):
    member = getattr(decision, "member", None)
    result = majority(decision)
    if not member or not result:
        return False
    con_rels = getattr(member, "con_rel_stances", []) or []
    if not con_rels:
        return False

    side = "CON" if result == "FOR" else "PRO"
    bill_stances = getattr(getattr(decision, "bill", None), "stance_for", []) if result == "FOR" else getattr(getattr(decision, "bill", None), "stance_agn", [])
    matched = []
    for rel_stance in con_rels:
        if not isinstance(rel_stance, (list, tuple)) or len(rel_stance) < 2:
            continue
        if str(rel_stance[1]).upper() != side:
            continue
        rel_issue = _stance_issue(rel_stance)
        for bill_stance in bill_stances or []:
            if _stance_issue(bill_stance) == rel_issue:
                matched.append(rel_stance)
                break

    if not matched:
        return False

    up_stances = getattr(decision, "for_stances", []) if result == "FOR" else getattr(decision, "agn_stances", [])
    return _importance_value(_top_importance(up_stances, default="D")) < _importance_value(_top_importance(matched, default="D"))


def strat_shifting_alliances(decision, strat=None):
    result = divided_groups(decision)
    setattr(decision, "_shifting_alliances_result", result)
    return result is not None


def strat_simple_consensus(decision, strat=None):
    return consensus(decision) is not None


def strat_deeper_analysis(decision, strat=None):
    return False


def strat_deeper_analysis2(decision, strat=None):
    return False


def strat_simple_majority(decision, strat=None):
    return majority(decision) is not None


def strat_normative(decision, strat=None):
    for_norms = getattr(decision, "for_bnorms", []) or []
    agn_norms = getattr(decision, "agn_bnorms", []) or []
    return (not for_norms and bool(agn_norms)) or (not agn_norms and bool(for_norms))


def strat_no_decision(decision, strat=None):
    return True


def strat_party(decision, strat=None):
    return strat_partisan(decision, strat)


TEST_REGISTRY = {
    "popular": strat_popular,
    "inconsistent_constituency": strat_inconsistent_constituency,
    "non_partisan": strat_non_partisan,
    "not_constitutional": strat_not_constitutional,
    "unimportant_bill": strat_unimportant_bill,
    "balance_the_books": strat_balance_the_books,
    "best_for_country": strat_best_for_country,
    "change_of_heart": strat_change_of_heart,
    "inoculation": strat_inoculation,
    "could_not_pass": strat_could_not_pass,
    "minimize_adverse_effects": strat_minimize_adverse_effects,
    "not_good_enough": strat_not_good_enough,
    "partisan": strat_partisan,
    "shifting_alliances": strat_shifting_alliances,
    "simple_consensus": strat_simple_consensus,
    "deeper_analysis": strat_deeper_analysis,
    "deeper_analysis2": strat_deeper_analysis2,
    "simple_majority": strat_simple_majority,
    "normative": strat_normative,
    "party": strat_party,
    "no_decision": strat_no_decision,
}


def run_test(test_code, decision, strat=None):
    key = str(test_code or "").strip().lower()
    key = key.replace("strat-", "").replace("-", "_")
    handler = TEST_REGISTRY.get(key)
    if not handler:
        return False
    return bool(handler(decision, strat))
