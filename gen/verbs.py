from gen.specials_gen import irregular_tense_alist


def gen_verb_ending(verb, ending):
    verb = str(verb or "")
    return verb + str(ending or "")


def irregular_verb_alists(verb):
    return irregular_tense_alist.get(str(verb or "").lower(), None)


def conjugate_verb(person_number_tense, verb):
    person = str(person_number_tense[0]).upper() if len(person_number_tense) > 0 else "3"
    number = str(person_number_tense[1]).upper() if len(person_number_tense) > 1 else "SING"
    tense = str(person_number_tense[2]).lower() if len(person_number_tense) > 2 else "present"
    verb = str(verb or "").lower()

    if not person:
        person = "3"
    if not number or number in {"UNSPEC", "ANY"}:
        number = "SING"
    elif number in {"PLURAL", "P"}:
        number = "PLUR"
    elif number in {"SINGULAR", "S"}:
        number = "SING"

    irr = irregular_verb_alists(verb)
    if irr:
        if tense == "past":
            if number == "PLUR" and "past_plur" in irr:
                return irr["past_plur"]
            return irr.get("past", verb)
        if tense in {"participle", "past_participle"}:
            return irr.get("past_participle", verb)
        if tense == "gerund":
            return irr.get("gerund", verb + "ing")
        if person == "1" and number == "SING" and "first_sing" in irr:
            return irr["first_sing"]
        if person == "2" and "second" in irr:
            return irr["second"]
        if number == "PLUR" and "plur" in irr:
            return irr["plur"]
        if person == "3" and number == "SING":
            return irr.get("third", verb + "s")
        return verb

    if tense == "past":
        if verb.endswith("e"):
            return verb + "d"
        if verb.endswith("y") and len(verb) > 1 and verb[-2] not in "aeiou":
            return verb[:-1] + "ied"
        return verb + "ed"

    if tense == "gerund":
        if verb.endswith("e") and not verb.endswith("ee"):
            return verb[:-1] + "ing"
        return verb + "ing"

    if person == "3" and number == "SING":
        if verb.endswith("y") and len(verb) > 1 and verb[-2] not in "aeiou":
            return verb[:-1] + "ies"
        if verb.endswith(("s", "x", "z", "ch", "sh")):
            return verb + "es"
        return verb + "s"

    return verb


def conjugation(verb, passive=False, gerund=False):
    base = str(verb or "")
    if gerund:
        return conjugate_verb(("3", "SING", "gerund"), base)
    if passive:
        return f"is {conjugate_verb(('3', 'SING', 'past_participle'), base)}"
    return conjugate_verb(("3", "SING", "present"), base)


def gen_verb(subject, verb, passive=False, tense="present", gerund=False):
    person = str(getattr(subject, "person", "3")).upper() if subject is not None else "3"
    number = str(getattr(subject, "number", "SING")).upper() if subject is not None else "SING"

    if isinstance(subject, dict):
        person = str(subject.get("person", "3")).upper()
        number = str(subject.get("number", "SING")).upper()

    if not person:
        person = "3"
    # Lisp parity: gen-get-feature returns 'unspec when no number is set;
    # English noun phrases default to singular. Treat unset/empty/unspec
    # as SING so 3rd-person singular agreement applies (e.g., "Country
    # supports" rather than "Country support").
    if not number or number in {"UNSPEC", "ANY"}:
        number = "SING"
    elif number in {"PLURAL", "P"}:
        number = "PLUR"
    elif number in {"SINGULAR", "S"}:
        number = "SING"

    if passive:
        participle = conjugate_verb((person, number, "past_participle"), verb)
        aux = "are" if number in {"PLUR", "P"} else "is"
        if str(tense).lower() == "past":
            aux = "were" if number in {"PLUR", "P"} else "was"
        return f"{aux} {participle}"

    if gerund:
        return conjugate_verb((person, number, "gerund"), verb)

    return conjugate_verb((person, number, str(tense).lower()), verb)
