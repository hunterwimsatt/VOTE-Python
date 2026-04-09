def _get_attr(obj, attr, default=None):
    if isinstance(obj, dict):
        return obj.get(attr, default)
    return getattr(obj, attr, default)


def get_node(name, db, no_print=False):
    target = str(name).upper()
    for item in getattr(db, "all_items", []) or []:
        symbol = str(_get_attr(item, "symbol", "")).upper()
        item_name = str(_get_attr(item, "name", "")).upper()
        synonyms = [str(v).upper() for v in _get_attr(item, "synonyms_list", _get_attr(item, "synonyms", [])) or []]
        if target in {symbol, item_name} or target in synonyms:
            return item
    if not no_print:
        print(f"No node found for {name}")
    return None


def get_isa(node, db):
    path = []
    visited = set()
    current = node
    while current:
        symbol = _get_attr(current, "symbol", _get_attr(current, "name"))
        if symbol in visited:
            break
        visited.add(symbol)
        path.append(symbol)
        isa_list = _get_attr(current, "isa", []) or []
        if not isa_list:
            break
        current = get_node(isa_list[0], db, no_print=True)
    return path


def isa_depth(node, db):
    return len(get_isa(node, db))


def generate_isa_sort_key(node, db):
    path = get_isa(node, db)
    return ".".join(reversed(path))
