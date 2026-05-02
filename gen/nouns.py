from gen.specials_gen import plural_alist, pronoun_alist


def string_last(value):
    text = str(value or "")
    return text[-1] if text else ""


def gen_plural(noun):
    noun = str(noun or "")
    lower = noun.lower()
    if lower in plural_alist:
        return plural_alist[lower]
    if lower.endswith("y") and len(lower) > 1 and lower[-2] not in "aeiou":
        return lower[:-1] + "ies"
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return lower + "es"
    return lower + "s"


def to_possessive(np_str):
    s = str(np_str or "")
    if not s:
        return s
    return s + "'" if s.endswith("s") else s + "'s"


def singular(obj):
    number = getattr(obj, "number", None) if not isinstance(obj, dict) else obj.get("number")
    if number is None:
        return True
    return str(number).upper() not in {"PLUR", "PLURAL", "P"}


def gen_get_feature(obj, feature, default=None):
    if isinstance(obj, dict):
        return obj.get(feature, default)
    return getattr(obj, feature, default)


def gen_pronoun(obj, case="NOM"):
    """
    Lisp parity (per gen-pronoun in lisp/gen/nouns.lisp, updated 3/9/2022):
    The current Lisp implementation hardcodes male/singular/third/human and
    ignores the underlying object's actual features. Mirror that behavior
    here so that members are always referred to with male singular pronouns
    ("he"/"him"/"his"). Plural objects still degrade gracefully via the
    pronoun_alist lookups below.
    """
    case = str(case).upper()
    if obj is not None and not singular(obj):
        key_plur = ("3", "PLUR", "ANY", case)
        return pronoun_alist.get(key_plur, "they" if case == "NOM" else "them")
    key = ("3", "SING", "MALE", case)
    return pronoun_alist.get(key, "he" if case == "NOM" else "him")


def gen_np(obj, case="NOM"):
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj

    name = gen_get_feature(obj, "english") or gen_get_feature(obj, "name") or gen_get_feature(obj, "symbol") or str(obj)
    if str(case).upper() == "POSS":
        return to_possessive(name)
    return name


def gen_np_list(values, case="NOM"):
    chunks = [gen_np(v, case=case) for v in values if v is not None]
    if not chunks:
        return ""
    if len(chunks) == 1:
        return chunks[0]
    if len(chunks) == 2:
        return f"{chunks[0]} and {chunks[1]}"
    return ", ".join(chunks[:-1]) + f", and {chunks[-1]}"
