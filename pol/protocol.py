from pol.utils import other_side


def _firm_decision(decision, side, reasons=None, downside=None):
    decision.result = str(side).upper() if side else None
    decision.reason = list(reasons or [])
    decision.downside = list(downside or [])
    return decision


def _majority_side(decision):
    for_len = getattr(decision, "number_for", len(getattr(decision, "for_stances", []) or []))
    agn_len = getattr(decision, "number_agn", len(getattr(decision, "agn_stances", []) or []))
    if for_len == agn_len:
        return None
    return "FOR" if for_len > agn_len else "AGN"


def _consensus_side(decision):
    mi_values = [
        getattr(decision, "MI_stance", None),
        getattr(decision, "MI_group", None),
        getattr(decision, "MI_credo", None),
        getattr(decision, "MI_record", None),
        getattr(decision, "MI_norm", None),
    ]
    sides = []
    for mi in mi_values:
        if isinstance(mi, (list, tuple)) and mi:
            sides.append(str(mi[0]).upper())
    if not sides:
        return None
    return sides[0] if len(set(sides)) == 1 else None


def protocol_popular(decision):
    side = _consensus_side(decision) or _majority_side(decision)
    if not side:
        return protocol_no_decision(decision)
    primary = getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", [])
    secondary = getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", [])
    return _firm_decision(decision, side, primary, secondary)


def protocol_non_partisan(decision):
    side = _consensus_side(decision) or _majority_side(decision)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []), getattr(decision, "agn_stances", []))


def protocol_not_constitutional(decision):
    return _firm_decision(decision, "AGN", getattr(decision, "agn_stances", []), getattr(decision, "for_stances", []))


def protocol_unimportant_bill(decision):
    side = _consensus_side(decision) or _majority_side(decision)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []), [])


def protocol_inconsistent_constituency(decision):
    return protocol_simple_consensus(decision)


def protocol_balance_the_books(decision):
    side = _majority_side(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []), getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", []))


def protocol_best_for_the_country(decision):
    return protocol_simple_consensus(decision)


def protocol_minimize_adverse_effects(decision):
    return protocol_simple_majority(decision)


def protocol_not_good_enough(decision):
    return _firm_decision(decision, "AGN", getattr(decision, "agn_stances", []), getattr(decision, "for_stances", []))


def protocol_partisan(decision):
    side = _majority_side(decision)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []), getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", []))


def protocol_shifting_alliances(decision):
    side = getattr(decision, "_shifting_alliances_result", None)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(
        decision,
        side,
        getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []),
        getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", []),
    )


def protocol_simple_consensus(decision):
    side = _consensus_side(decision)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []), getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", []))


def protocol_normative(decision):
    for_norms = getattr(decision, "for_bnorms", []) or []
    agn_norms = getattr(decision, "agn_bnorms", []) or []
    if for_norms and not agn_norms:
        side = "FOR"
        primary = for_norms
        secondary = []
    elif agn_norms and not for_norms:
        side = "AGN"
        primary = agn_norms
        secondary = []
    else:
        side = _majority_side(decision)
        if not side:
            return protocol_no_decision(decision)
        primary = getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", [])
        secondary = getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", [])
    return _firm_decision(decision, side, primary, secondary)


def protocol_simple_majority(decision):
    side = _majority_side(decision)
    if not side:
        return protocol_no_decision(decision)
    return _firm_decision(decision, side, getattr(decision, "for_stances", []) if side == "FOR" else getattr(decision, "agn_stances", []), getattr(decision, "agn_stances", []) if side == "FOR" else getattr(decision, "for_stances", []))


def print_majority_stances(decision, result):
    primary = getattr(decision, "for_stances", []) if str(result).upper() == "FOR" else getattr(decision, "agn_stances", [])
    print(f"Majority stances for {result}: {primary}")


def protocol_no_decision(decision):
    decision.result = None
    decision.reason = []
    decision.downside = []
    return decision


PROTOCOL_REGISTRY = {
    "popular": protocol_popular,
    "non_partisan": protocol_non_partisan,
    "not_constitutional": protocol_not_constitutional,
    "unimportant_bill": protocol_unimportant_bill,
    "inconsistent_constituency": protocol_inconsistent_constituency,
    "balance_the_books": protocol_balance_the_books,
    "best_for_country": protocol_best_for_the_country,
    "best_for_the_country": protocol_best_for_the_country,
    "minimize_adverse_effects": protocol_minimize_adverse_effects,
    "not_good_enough": protocol_not_good_enough,
    "partisan": protocol_partisan,
    "shifting_alliances": protocol_shifting_alliances,
    "simple_consensus": protocol_simple_consensus,
    "normative": protocol_normative,
    "simple_majority": protocol_simple_majority,
    "no_decision": protocol_no_decision,
}


def run_protocol(protocol_name, decision):
    key = str(protocol_name or "").strip().lower()
    key = key.replace("protocol-", "").replace("-", "_")
    handler = PROTOCOL_REGISTRY.get(key)
    if handler:
        return handler(decision)
    return protocol_no_decision(decision)
