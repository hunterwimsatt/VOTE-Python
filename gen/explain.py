from gen.downside import english_rationale
from gen.nouns import gen_np
from gen.preamble import preamble


_sarcasm_flag = False


def flip_side(side):
    side = str(side).upper()
    return "AGN" if side in {"FOR", "PRO"} else "FOR"


def sarcasm():
    return _sarcasm_flag


def set_sarcasm(value):
    global _sarcasm_flag
    _sarcasm_flag = bool(value)


def sarcastic_explanation(decision):
    member = gen_np(getattr(decision, "member", None))
    result = str(getattr(decision, "result", "?")).upper()
    return f"Sure, because it is obviously always smart for {member} to vote {result} no matter what."


def explain_to_audience(decision, group_id=None):
    if sarcasm():
        return sarcastic_explanation(decision)

    decision.explanation_preamble = preamble(decision)
    rationale = english_rationale(decision)
    audience = f" Audience focus: {group_id}." if group_id else ""
    return f"{rationale}{audience}"
