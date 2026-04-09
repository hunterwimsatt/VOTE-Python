def _normalize_vote(vote):
    if isinstance(vote, (list, tuple)) and len(vote) >= 2:
        return str(vote[0]).upper(), str(vote[1]).upper()
    return str(vote).upper(), None


def diff_match(list1, list2):
    right_map = {_normalize_vote(v)[0]: _normalize_vote(v)[1] for v in list2}
    diffs = []
    for vote in list1:
        bill, side = _normalize_vote(vote)
        if bill not in right_map:
            diffs.append(("missing", vote))
        elif right_map[bill] != side:
            diffs.append(("different", vote, right_map[bill]))
    return diffs


def print_diffs(list1, list2):
    for diff in diff_match(list1, list2):
        print(diff)


def mdiff(mem1, mem2):
    votes1 = getattr(mem1, "votes", []) or []
    votes2 = getattr(mem2, "votes", []) or []
    return diff_match(votes1, votes2)


def partial_match(left, right):
    left_map = {_normalize_vote(v)[0]: _normalize_vote(v)[1] for v in left}
    right_map = {_normalize_vote(v)[0]: _normalize_vote(v)[1] for v in right}
    keys = set(left_map.keys()) & set(right_map.keys())
    if not keys:
        return 0.0
    matches = sum(1 for k in keys if left_map[k] == right_map[k])
    return matches / len(keys)


def consistent(member):
    credo = getattr(member, "credo", []) or []
    stances = getattr(member, "stances", []) or []
    if not credo or not stances:
        return True
    credo_topics = {str(c[0]).upper() for c in credo if isinstance(c, (list, tuple)) and c}
    return any(str(s[0]).upper() in credo_topics for s in stances if isinstance(s, (list, tuple)) and s)
