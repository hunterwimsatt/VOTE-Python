from gen.gen_utils import get_importance, get_issue, get_side
from gen.nouns import gen_np, gen_np_list, gen_pronoun, singular
from gen.specials_gen import gen_pick_one
from gen.verbs import gen_verb


def flip_stance(stance):
    if not isinstance(stance, (list, tuple)) or len(stance) < 2:
        return stance
    swapped = list(stance)
    side = str(swapped[1]).upper()
    swapped[1] = "CON" if side in {"PRO", "FOR"} else "PRO"
    return swapped


_ISSUE_INDEX_CACHE = {}


def _issue_key(issue):
    if issue is None:
        return ""
    if isinstance(issue, str):
        return issue
    return getattr(issue, "symbol", None) or getattr(issue, "name", None) or str(issue)


def _build_issue_index(manager):
    issues_db = manager.databases.get("ISSUES") if manager else None
    if not issues_db:
        return {}
    index = {}
    for issue in issues_db.all_items:
        keys = {
            str(getattr(issue, "symbol", "") or "").upper(),
            str(getattr(issue, "name", "") or "").upper(),
        }
        synonyms = getattr(issue, "synonyms_list", getattr(issue, "synonyms", [])) or []
        keys.update(str(s).upper() for s in synonyms if s)
        for key in keys:
            if key:
                index[key] = issue
    return index


def _resolve_issue(decision, issue_token):
    if not issue_token:
        return None
    manager = getattr(decision, "manager", None)
    if not manager:
        return None
    cache_key = id(manager)
    if cache_key not in _ISSUE_INDEX_CACHE:
        _ISSUE_INDEX_CACHE[cache_key] = _build_issue_index(manager)
    return _ISSUE_INDEX_CACHE[cache_key].get(str(issue_token).upper())


def _sarcasm_active():
    try:
        from gen.explain import sarcasm
        return sarcasm()
    except Exception:
        return False


def english_issue_phrase(issue, side):
    issue_type = str(getattr(issue, "type", "") or "").lower()
    side = str(side).upper()
    if issue_type == "principle":
        return gen_pick_one(None, "the belief in", "the principle of")
    if issue_type == "right":
        return "the right of"
    if issue_type == "proposal":
        return "the proposal of"
    if issue_type == "policy":
        return "the policy of"
    if issue_type == "group":
        if _sarcasm_active():
            side = "AGN" if side in {"PRO", "FOR"} else "FOR"
        return "the legitimate concerns of" if side in {"PRO", "FOR"} else "the special interests of"
    if issue_type == "cause":
        return "the cause of"
    if issue_type == "program":
        return "the program of"
    if issue_type == "nomination":
        return "the nomination and appointment of"
    if issue_type == "problem":
        return "the problem of"
    if issue_type == "foreign":
        return gen_pick_one(
            "American involvement in",
            "our country's role in",
            "our country's relations with",
        )
    return None


def eng_stance(subject, stance, decision=None):
    text = f"{gen_np(subject, 'subj')}"
    verb_phrase = eng_stance2(subject, stance)
    issue_phrase = eng_stance_issue(stance, decision=decision)
    return f"{text}{verb_phrase}{issue_phrase}."


def eng_stance2(subject, stance):
    side = str(get_side(stance) or "").lower()
    if side in {"pro", "for"}:
        if _is_issue(subject):
            return " " + english_issue_pro(subject, stance) + " "
        if _is_record(subject):
            return " " + english_record_pro(subject, stance) + " "
        return " " + english_pro(subject, stance) + " "
    if side in {"con", "agn"}:
        if _is_issue(subject):
            return " " + english_issue_con(subject, stance) + " "
        if _is_record(subject):
            return " " + english_record_con(subject, stance) + " "
        return " " + english_con(subject, stance) + " "
    return " "


def eng_stance_issue(stance, decision=None):
    """
    Mirror Lisp eng-stance-issue: pick a phrase + the issue's English text.
    For important stances (A/B), prefer pro_english/con_english (matching
    sarcasm flip when active); otherwise use issue.english or issue.name.
    """
    issue_token = get_issue(stance)
    issue = _resolve_issue(decision, issue_token) if decision else None
    side = get_side(stance)
    side_norm = str(side).upper()
    importance = str(get_importance(stance)).upper()

    phrase = english_issue_phrase(issue or issue_token, side)

    issue_text = ""
    if issue is not None:
        important = importance in {"A", "B"}
        sarcasm_on = _sarcasm_active()
        if important:
            if side_norm in {"PRO", "FOR"}:
                candidate = getattr(issue, "con_english", None) if sarcasm_on else getattr(issue, "pro_english", None)
            elif side_norm in {"CON", "AGN"}:
                candidate = getattr(issue, "pro_english", None) if sarcasm_on else getattr(issue, "con_english", None)
            else:
                candidate = None
            if candidate:
                issue_text = str(candidate)
        if not issue_text:
            for attr in ("english", "name", "symbol"):
                value = getattr(issue, attr, None)
                if value:
                    issue_text = str(value)
                    break
    else:
        issue_text = str(issue_token or "")

    issue_text = issue_text.strip()
    if phrase:
        return f"{phrase} {issue_text}"
    return issue_text


def english_pro(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"{gen_verb(subject, 'be', tense='present')} unwavering in {gen_pronoun(subject, 'poss')} support of",
            f"{gen_verb(subject, 'stress', tense='present')} {gen_pronoun(subject, 'poss')} long-standing support of",
            f"{gen_verb(subject, 'emphasize', tense='present')} {gen_pronoun(subject, 'poss')} deep-rooted support of",
            f"unwaveringly {gen_verb(subject, 'endorse', tense='present')}",
            f"completely {gen_verb(subject, 'support', tense='present')}",
            f"{gen_verb(subject, 'be', tense='present')} a champion of",
            f"{gen_verb(subject, 'be', tense='present')} a staunch defender of",
            f"{gen_verb(subject, 'be', tense='present')} deeply committed to",
            f"{gen_verb(subject, 'have', tense='present')} always stood for",
            f"{gen_verb(subject, 'have', tense='present')} always felt strongly about",
            f"{gen_verb(subject, 'have', tense='present')} always believed in",
        )
    if imp == "b":
        return gen_pick_one(
            f"strongly {gen_verb(subject, 'support', tense='present')}",
            f"readily {gen_verb(subject, 'endorse', tense='present')}",
            f"{gen_verb(subject, 'be', tense='present')} a defender of",
            f"{gen_verb(subject, 'believe', tense='present')} in",
            f"{gen_verb(subject, 'feel', tense='present')} strongly in favor of",
            f"{gen_verb(subject, 'care', tense='present')} deeply about",
            f"{gen_verb(subject, 'be', tense='present')} eager to support",
            f"{gen_verb(subject, 'stand', tense='present')} for",
            f"{gen_verb(subject, 'be', tense='present')} committed to",
            f"{gen_verb(subject, 'be', tense='present')} eager to show {gen_pronoun(subject, 'poss')} support for",
            f"{gen_verb(subject, 'be', tense='present')} strongly in favor of",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'approve', tense='present')} of",
        f"{gen_verb(subject, 'endorse', tense='present')}",
        f"{gen_verb(subject, 'be', tense='present')} for",
        f"{gen_verb(subject, 'care', tense='present')} about",
        f"{gen_verb(subject, 'support', tense='present')}",
        f"{gen_verb(subject, 'be', tense='present')} in favor of",
    )


def english_con(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"{gen_verb(subject, 'be', tense='present')} unwavering in {gen_pronoun(subject, 'poss')} opposition to",
            f"{gen_verb(subject, 'be', tense='present')} {'a longtime opponent' if singular(subject) else 'longtime opponents'} of",
            f"{gen_verb(subject, 'be', tense='present')} adamantly opposed to",
            f"{gen_verb(subject, 'oppose', tense='future')} till {gen_pronoun(subject, 'poss')} dying day",
            f"{gen_verb(subject, 'have', tense='present')} never supported",
        )
    if imp == "b":
        return gen_pick_one(
            f"{gen_verb(subject, 'be', tense='present')} {'an opponent' if singular(subject) else 'opponents'} of",
            f"{gen_verb(subject, 'be', tense='present')} an opponent of",
            f"{gen_verb(subject, 'be', tense='present')} strongly opposed to",
            f"strongly {gen_verb(subject, 'oppose', tense='present')}",
            f"firmly {gen_verb(subject, 'oppose', tense='present')}",
            f"{gen_verb(subject, 'be', tense='present')} strongly against",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'be', tense='present')} opposed to",
        f"{gen_verb(subject, 'oppose', tense='present')}",
        f"{gen_verb(subject, 'object', tense='present')} to",
        f"{gen_verb(subject, 'be', tense='present')} against",
    )


def english_issue_pro(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"{gen_verb(subject, 'be', tense='present')} an essential element of",
            f"{gen_verb(subject, 'be', tense='present')} always part of",
            f"{gen_verb(subject, 'be', tense='present')} of fundamental importance for",
        )
    if imp == "b":
        return gen_pick_one(
            f"{gen_verb(subject, 'uphold', tense='present')}",
            f"{gen_verb(subject, 'reinforce', tense='present')}",
            f"{gen_verb(subject, 'be', tense='present')} important for",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'be', tense='present')} compatible with",
        f"{gen_verb(subject, 'be', tense='present')} consistent with",
    )


def english_issue_con(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"strongly {gen_verb(subject, 'oppose', tense='present')}",
            f"{gen_verb(subject, 'stand', tense='present')} completely against",
        )
    if imp == "b":
        return gen_pick_one(
            f"{gen_verb(subject, 'challenge', tense='present')}",
            f"{gen_verb(subject, 'oppose', tense='present')}",
            f"{gen_verb(subject, 'stand', tense='present')} firmly against",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'take', tense='present')} issue with",
        f"{gen_verb(subject, 'question', tense='present')}",
        f"{gen_verb(subject, 'stand', tense='present')} against",
        f"{gen_verb(subject, 'be', tense='present')} in opposition to",
    )


def english_record_pro(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"{gen_verb(subject, 'demonstrate', tense='present')} firm support for",
            f"{gen_verb(subject, 'show', tense='present')} strong support for",
        )
    if imp == "b":
        return gen_pick_one(
            f"{gen_verb(subject, 'demonstrate', tense='present')} support for",
            f"{gen_verb(subject, 'show', tense='present')} support for",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'reveal', tense='present')} support for",
    )


def english_record_con(subject, stance):
    imp = str(get_importance(stance)).lower()
    if imp == "a":
        return gen_pick_one(
            f"{gen_verb(subject, 'demonstrate', tense='present')} firm opposition to",
            f"{gen_verb(subject, 'show', tense='present')} strong opposition to",
        )
    if imp == "b":
        return gen_pick_one(
            f"{gen_verb(subject, 'demonstrate', tense='present')} opposition to",
            f"{gen_verb(subject, 'show', tense='present')} opposition to",
        )
    return gen_pick_one(
        f"{gen_verb(subject, 'reveal', tense='present')} opposition to",
    )


def say_reasons(subject, reasons, decision=None):
    chunks = [eng_stance(subject, reason, decision=decision) for reason in reasons]
    return "; ".join(chunks)


def say_pc(issue, stream=None):
    text = f"pros and cons around {issue}"
    if stream is not None:
        stream.write(text)
    return text


def say_side(issue, side, reasons, stream=None):
    text = f"{english_issue_phrase(issue, side)} because {gen_np_list(reasons)}"
    if stream is not None:
        stream.write(text)
    return text


def say_opposite(issue, stream=None):
    text = f"the opposite view on {issue}"
    if stream is not None:
        stream.write(text)
    return text


def _is_issue(subject):
    """
    Lisp parity: (or (bill-p self) (issue-p self))
    Subject is an "issue" only when it is a Bill or Issue domain object.
    Members can have an `issues` attribute (e.g., ['PROGRESSIVE']) but they
    are not issues themselves and must not be classified as such.
    """
    if subject is None:
        return False
    cls_name = type(subject).__name__.lower()
    if cls_name in {"bill", "issue"}:
        return True
    return False


def _is_record(subject):
    """
    Lisp parity: is-record? checks if subject is the *record* object,
    represented by the singleton string "RECORD" or a Lex-NP whose name
    contains "record" (e.g., "the record", "his voting record").
    """
    if subject is None:
        return False
    if isinstance(subject, str):
        text = subject.lower()
        return text == "record" or text.endswith("record") or "record" in text
    name = getattr(subject, "name", "") if subject is not None else ""
    return str(name).lower().endswith("record")
