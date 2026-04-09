from gen.specials_gen import gen_pick_one


def _slot(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def norm(stance):
    if not isinstance(stance, (list, tuple)) or len(stance) < 1:
        return False
    text = str(stance[0]).upper()
    return text in {"NORM", "NORMAL", "NORMATIVE"}


def get_subject(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 3:
        return stance[3]
    return None


def get_issue(stance):
    if isinstance(stance, (list, tuple)) and stance:
        return stance[0]
    return None


def get_side(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 1:
        return str(stance[1]).upper()
    return None


def get_importance(stance, default="C"):
    if isinstance(stance, (list, tuple)) and len(stance) > 2:
        return str(stance[2]).upper()
    if isinstance(stance, dict):
        return str(stance.get("importance", default)).upper()
    return str(_slot(stance, "importance", default)).upper()
