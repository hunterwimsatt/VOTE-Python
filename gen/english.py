from gen.gen_utils import get_importance, get_issue, get_side
from gen.nouns import gen_np, gen_np_list


def flip_stance(stance):
    if not isinstance(stance, (list, tuple)) or len(stance) < 2:
        return stance
    swapped = list(stance)
    side = str(swapped[1]).upper()
    swapped[1] = "CON" if side in {"PRO", "FOR"} else "PRO"
    return swapped


def english_issue_phrase(issue, side):
    issue_name = str(issue).replace("-", " ").lower()
    side = str(side).upper()
    if side in {"PRO", "FOR"}:
        return f"support for {issue_name}"
    return f"opposition to {issue_name}"


def eng_stance(subject, stance):
    issue = get_issue(stance)
    side = get_side(stance)
    imp = get_importance(stance)
    subj_txt = gen_np(subject)
    phrase = english_issue_phrase(issue, side)
    return f"{subj_txt} values {phrase} ({imp})"


def eng_stance2(subject, stance):
    return eng_stance(subject, stance)


def eng_stance_issue(stance):
    return english_issue_phrase(get_issue(stance), get_side(stance))


def english_pro(subject, stance):
    return eng_stance(subject, [get_issue(stance), "PRO", get_importance(stance), None, None])


def english_con(subject, stance):
    return eng_stance(subject, [get_issue(stance), "CON", get_importance(stance), None, None])


def english_issue_pro(subject, stance):
    return english_pro(subject, stance)


def english_issue_con(subject, stance):
    return english_con(subject, stance)


def say_reasons(subject, reasons):
    chunks = [eng_stance(subject, reason) for reason in reasons]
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
