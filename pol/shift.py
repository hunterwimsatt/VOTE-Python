from pol.utils import other_side


def _stance_issue(stance):
    if isinstance(stance, (list, tuple)) and stance:
        return str(stance[0]).upper()
    return None


def _stance_side(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 1:
        side = str(stance[1]).upper()
        return {"FOR": "PRO", "AGN": "CON"}.get(side, side)
    return None


def _stance_importance(stance):
    return stance[2] if isinstance(stance, (list, tuple)) and len(stance) > 2 else "C"


def divided_groups(decision):
    group_for = getattr(decision, "group_for", []) or []
    group_agn = getattr(decision, "group_agn", []) or []
    no_credo = getattr(decision, "MI_credo", None) is None
    beliefs = getattr(getattr(decision, "member", None), "credo", []) or []

    fors = _remove_intersection(group_for, group_agn)
    agns = _remove_intersection(group_agn, group_for)

    if fors and agns and no_credo and beliefs:
        return resolve_credo_conflicts(decision, fors=fors, agns=agns)
    return None


def _remove_intersection(left, right):
    return [s for s in (left or []) if not any(stance_relation_alike(s, r) for r in (right or []))]


def equal_stance_rel_import(st1, st2):
    return _stance_importance(st1) == _stance_importance(st2)


def stance_relation_alike(st1, st2):
    if not (isinstance(st1, (list, tuple)) and isinstance(st2, (list, tuple))):
        return False
    source1 = str(st1[3]).upper() if len(st1) > 3 else ""
    source2 = str(st2[3]).upper() if len(st2) > 3 else ""
    db1 = str(st1[4]).upper() if len(st1) > 4 else ""
    db2 = str(st2[4]).upper() if len(st2) > 4 else ""
    side1 = _stance_side(st1)
    side2 = _stance_side(st2)
    return source1 == source2 and db1 == db2 and side1 == side2


def stance_opposite(s1, s2):
    return _stance_issue(s1) == _stance_issue(s2) and str(_stance_side(s1)).upper() == other_side(_stance_side(s2))


def find_intersection(values1, values2, pred):
    out = []
    for item1 in values1:
        if any(pred(item1, item2) for item2 in values2):
            out.append(item1)
    return out


def find_stance_conflicts(st1, st2):
    return find_intersection(st1 or [], st2 or [], stance_opposite)


def resolve_credo_conflicts(decision, fors=None, agns=None):
    credo = getattr(getattr(decision, "member", None), "credo", []) or []
    for_stances = fors if fors is not None else (getattr(decision, "for_stances", []) or [])
    agn_stances = agns if agns is not None else (getattr(decision, "agn_stances", []) or [])

    conflicts_for = find_credo_conflicts(credo, for_stances, decision=decision)
    conflicts_agn = find_credo_conflicts(credo, agn_stances, decision=decision)

    if not conflicts_for and not conflicts_agn:
        return None
    if conflicts_for and conflicts_agn:
        return None
    if conflicts_for:
        return "AGN"
    if conflicts_agn:
        return "FOR"
    return None


def _lookup_group_stances(decision, group_symbol):
    manager = getattr(decision, "manager", None)
    if manager is None:
        manager = getattr(decision, "_manager", None)
    if manager is None:
        return []

    groups_db = getattr(manager, "databases", {}).get("GROUPS")
    if not groups_db:
        return []

    key = str(group_symbol or "").upper()
    for group in groups_db.all_items:
        symbol = str(getattr(group, "symbol", "")).upper()
        name = str(getattr(group, "name", "")).upper()
        if key and key in {symbol, name}:
            return list(getattr(group, "stances", []) or [])
    return []


def find_credo_stance_conflicts(st, beliefs, decision=None):
    if not isinstance(st, (list, tuple)) or len(st) < 4:
        return []
    group_symbol = st[3]
    group_stances = _lookup_group_stances(decision, group_symbol) if decision is not None else []
    return find_stance_conflicts(beliefs, group_stances)


def find_credo_conflicts(beliefs, stance_list, decision=None):
    conflicts = []
    for stance in stance_list or []:
        found = find_credo_stance_conflicts(stance, beliefs, decision=decision)
        if found:
            conflicts.append(found)
    return conflicts
