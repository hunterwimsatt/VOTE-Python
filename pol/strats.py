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


def _stance_side(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 1:
        side = str(stance[1]).upper()
        return {"FOR": "PRO", "AGN": "CON"}.get(side, side)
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


_issue_synonym_index_cache = {}


def _build_issue_synonym_index(decision):
    """LISP `reveal-issue` resolves a stance's issue symbol through the issue
    database's synonym table.  Two stances whose issue tokens are different
    synonyms of the same canonical issue (e.g. `BILL-OF-RIGHTS` and
    `CONSTITUTION` -> ISSUE.2591) are considered to match.  Build a
    canonical-symbol lookup so `_stances_match` mirrors that behaviour."""
    manager = getattr(decision, "manager", None) or getattr(decision, "_manager", None)
    if manager is None:
        return None
    cached = _issue_synonym_index_cache.get(id(manager))
    if cached is not None:
        return cached
    issues_db = getattr(manager, "databases", {}).get("ISSUES") if manager else None
    if not issues_db:
        return None
    index = {}
    for issue in getattr(issues_db, "all_items", []) or []:
        symbol = str(getattr(issue, "symbol", "") or "").upper()
        if not symbol:
            continue
        index[symbol] = symbol
        name = str(getattr(issue, "name", "") or "").upper()
        if name:
            index.setdefault(name, symbol)
        synonyms = getattr(issue, "synonyms_list", None)
        if synonyms is None:
            synonyms = getattr(issue, "synonyms", []) or []
        for syn in synonyms:
            key = str(syn or "").upper()
            if key:
                index.setdefault(key, symbol)
    _issue_synonym_index_cache[id(manager)] = index
    return index


def _resolve_issue_symbol(decision, token):
    if not token:
        return ""
    key = str(token).upper()
    index = _build_issue_synonym_index(decision)
    if not index:
        return key
    return index.get(key, key)


def _stances_match(stance_a, stance_b, decision=None):
    if decision is not None:
        a = _resolve_issue_symbol(decision, _stance_issue(stance_a))
        b = _resolve_issue_symbol(decision, _stance_issue(stance_b))
    else:
        a = _stance_issue(stance_a)
        b = _stance_issue(stance_b)
    return a == b and _stance_side(stance_a) == _stance_side(stance_b)


def _firm_decision(decision, side, reasons=None, downside=None):
    decision.result = str(side).upper() if side else None
    decision.reason = list(reasons or [])
    decision.downside = list(downside or [])
    return True


def _set_decision_outcome(decision, side):
    side = str(side).upper() if side else None
    if side == "FOR":
        reasons = getattr(decision, "for_stances", []) or []
        downside = getattr(decision, "agn_stances", []) or []
    elif side == "AGN":
        reasons = getattr(decision, "agn_stances", []) or []
        downside = getattr(decision, "for_stances", []) or []
    else:
        reasons = []
        downside = []
    return _firm_decision(decision, side, reasons, downside)


def _get_mi_level(decision, side):
    stances = getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", [])
    return _top_importance(stances or [], default="D")


def _get_mi_bill_level(decision, side):
    bill = getattr(decision, "bill", None)
    if not bill:
        return None
    stances = getattr(bill, "stance_for", []) if side == "FOR" else getattr(bill, "stance_agn", [])
    return _top_importance(stances or [], default=None)


def _match_con_rel_stances_for_agn(decision, side):
    bill = getattr(decision, "bill", None)
    member = getattr(decision, "member", None)
    if not bill or not member:
        return []
    bill_stances = getattr(bill, "stance_for", []) if side == "FOR" else getattr(bill, "stance_agn", [])
    con_rel_stances = getattr(member, "con_rel_stances", []) or []
    matches = []
    for bill_stance in bill_stances or []:
        for rel_stance in con_rel_stances:
            if _stances_match(bill_stance, rel_stance, decision):
                matches.append(rel_stance)
    return matches


def _update_con_rel_stances(decision):
    decision.con_rel_for_stances = _match_con_rel_stances_for_agn(decision, "FOR")
    decision.con_rel_agn_stances = _match_con_rel_stances_for_agn(decision, "AGN")


def _get_mi_con_rel_level(decision, side):
    stances = getattr(decision, "con_rel_for_stances", []) if side == "FOR" else getattr(decision, "con_rel_agn_stances", [])
    return _top_importance(stances or [], default=None)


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
    source_conflicts = getattr(decision, "split_group", []) or []
    result = consensus(decision)
    if source_conflicts and result:
        return _set_decision_outcome(decision, result)
    return False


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
    if party_conflict and _top_importance(credo_stances) == "A":
        return _set_decision_outcome(decision, credo_side)
    return False


def strat_not_constitutional(decision, strat=None):
    _, agn_stances = _stances(decision)
    if consensus(decision) != "AGN":
        return False
    if any(_stance_issue(s) == "CONSTITUTION" for s in agn_stances):
        return _set_decision_outcome(decision, "AGN")
    return False


def strat_unimportant_bill(decision, strat=None):
    bill = getattr(decision, "bill", None)
    result = consensus(decision)
    if str(getattr(bill, "importance", "C")).upper() == "C" and result:
        return _set_decision_outcome(decision, result)
    return False


def strat_balance_the_books(decision, strat=None):
    result = majority(decision)
    if result and bool(getattr(decision, "split_record", False)):
        return _set_decision_outcome(decision, result)
    return False


def strat_best_for_country(decision, strat=None):
    result = consensus(decision)
    if not result:
        return False
    group_for = getattr(decision, "group_for", []) or []
    group_agn = getattr(decision, "group_agn", []) or []
    country_for = any(_stance_source(s) == "COUNTRY" for s in group_for)
    country_agn = any(_stance_source(s) == "COUNTRY" for s in group_agn)
    if result == "FOR":
        return _set_decision_outcome(decision, result) if country_for and not country_agn else False
    return _set_decision_outcome(decision, result) if country_agn and not country_for else False


def strat_change_of_heart(decision, strat=None):
    result = majority(decision)
    if result and bool(getattr(decision, "split_credo", False)):
        return _set_decision_outcome(decision, result)
    return False


def strat_inoculation(decision, strat=None):
    result = majority(decision)
    if not result:
        return False
    group_for = getattr(decision, "group_for", []) or []
    group_agn = getattr(decision, "group_agn", []) or []
    if not (group_for and group_agn):
        return False
    combined = group_for + group_agn
    if _importance_value(_top_importance(combined, default="D")) < _importance_value("B"):
        return _set_decision_outcome(decision, result)
    return False


def strat_could_not_pass(decision, strat=None):
    if majority(decision) != "AGN":
        return False
    bill = getattr(decision, "bill", None)
    tally = getattr(bill, "vote_tally", []) if bill else []
    if isinstance(tally, (list, tuple)):
        # Common shape from translated data: ["PASSED"|"FAILED", FOR_COUNT, AGN_COUNT, ...]
        if len(tally) >= 3 and isinstance(tally[1], (int, float)) and isinstance(tally[2], (int, float)):
            if tally[2] != 0 and (tally[1] / tally[2]) < 1:
                return _set_decision_outcome(decision, "AGN")
            return False
        # Fallback shape: [FOR_COUNT, AGN_COUNT]
        if len(tally) >= 2 and isinstance(tally[0], (int, float)) and isinstance(tally[1], (int, float)):
            if tally[1] != 0 and (tally[0] / tally[1]) < 1:
                return _set_decision_outcome(decision, "AGN")
            return False
    return False


def strat_minimize_adverse_effects(decision, strat=None):
    result = majority(decision)
    if not result:
        return False
    up_level = _get_mi_level(decision, result)
    down_level = _get_mi_level(decision, "AGN" if result == "FOR" else "FOR")
    if _importance_value(up_level) > _importance_value(down_level):
        return _set_decision_outcome(decision, result)
    return False


def strat_not_good_enough(decision, strat=None):
    result = majority(decision)
    if result != "FOR":
        return False
    up_level = _get_mi_level(decision, "FOR")
    bill_level = _get_mi_bill_level(decision, "FOR")
    if bill_level and _importance_value(up_level) > _importance_value(bill_level):
        return _set_decision_outcome(decision, "AGN")
    return False


def strat_partisan(decision, strat=None):
    member = getattr(decision, "member", None)
    result = majority(decision)
    if not member or not result:
        return False
    _update_con_rel_stances(decision)
    mi_up = _get_mi_level(decision, result)
    opposite = "AGN" if result == "FOR" else "FOR"
    mi_con = _get_mi_con_rel_level(decision, opposite)
    if mi_con and _importance_value(mi_up) < _importance_value(mi_con):
        return _set_decision_outcome(decision, result)
    return False


def strat_shifting_alliances(decision, strat=None):
    result = divided_groups(decision)
    setattr(decision, "_shifting_alliances_result", result)
    if result is not None:
        return _set_decision_outcome(decision, result)
    return False


def strat_simple_consensus(decision, strat=None):
    result = consensus(decision)
    if result:
        return _set_decision_outcome(decision, result)
    return False


def strat_deeper_analysis(decision, strat=None):
    return False


def strat_deeper_analysis2(decision, strat=None):
    return False


def strat_simple_majority(decision, strat=None):
    result = majority(decision)
    if result:
        return _set_decision_outcome(decision, result)
    return False


def strat_normative(decision, strat=None):
    for_norms = getattr(decision, "for_bnorms", []) or []
    agn_norms = getattr(decision, "agn_bnorms", []) or []
    if not for_norms and agn_norms:
        return _firm_decision(decision, "AGN", agn_norms, [])
    if not agn_norms and for_norms:
        return _firm_decision(decision, "FOR", for_norms, [])
    return False


def strat_no_decision(decision, strat=None):
    return _firm_decision(decision, None, [], [])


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
