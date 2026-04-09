def _item_get(value, idx, default=None):
    if isinstance(value, (list, tuple)) and len(value) > idx:
        return value[idx]
    return default


def stance_equal(s1, s2):
    return list(s1) == list(s2)


def stance_alike(s1, s2):
    return _item_get(s1, 0) == _item_get(s2, 0) and _item_get(s1, 1) == _item_get(s2, 1)


def relation_alike(r1, r2):
    return _item_get(r1, 0) == _item_get(r2, 0) and _item_get(r1, 1) == _item_get(r2, 1)


def remove_intersection(left, right, predicate):
    result = []
    for item in left:
        if not any(predicate(item, other) for other in right):
            result.append(item)
    return result
