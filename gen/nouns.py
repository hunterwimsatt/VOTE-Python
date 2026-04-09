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
    person = str(gen_get_feature(obj, "person", "3")).upper()
    number = "SING" if singular(obj) else "PLUR"
    gender = str(gen_get_feature(obj, "gender", "ANY")).upper()
    case = str(case).upper()

    key = (person, number, gender, case)
    if key in pronoun_alist:
        return pronoun_alist[key]
    key2 = (person, number, "ANY", case)
    return pronoun_alist.get(key2, "they" if case == "NOM" else "them")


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
