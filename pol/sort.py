def _value(obj, key):
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def create_sort_key_proc(db, slots):
    def key_fn(item):
        values = []
        for slot in slots:
            value = _value(item, slot)
            values.append(str(value or ""))
        return tuple(values)
    return key_fn


def sort_command(db, *slots):
    if not slots:
        db.sort_db()
        return
    key_fn = create_sort_key_proc(db, slots)
    db.sort_db(key_func=key_fn)


def invert_instances(node, db):
    symbol = _value(node, "symbol") or _value(node, "name")
    out = []
    for item in getattr(db, "all_items", []) or []:
        isa = _value(item, "isa") or []
        if symbol in isa:
            out.append(item)
    return out
