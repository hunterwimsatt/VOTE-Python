def check_type_rels(values):
    issues = []
    for value in values:
        if isinstance(value, (list, tuple)) and len(value) >= 2:
            issues.append(value)
    return issues


def check_all(manager):
    report = {}
    for db_name, db_obj in manager.databases.items():
        report[db_name] = len(getattr(db_obj, "all_items", []) or [])
    return report
