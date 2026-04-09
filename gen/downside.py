from gen.english import eng_stance
from gen.nouns import gen_np


def gen_record_np(member):
    return gen_np(member)


def gen_downside_intro(decision):
    return "I recognize the downside of this decision includes:"


def gen_downside_record_intro(decision):
    return "My previous record shows similar tradeoffs:"


def english_record_pro(subject, stance):
    return eng_stance(subject, stance)


def english_record_con(subject, stance):
    return eng_stance(subject, stance)


def english_rationale(decision, stream=None):
    subject = getattr(decision, "member", None)
    reasons = getattr(decision, "reason", []) or []
    downside = getattr(decision, "downside", []) or []

    chunks = []
    if reasons:
        chunks.append("Reasons: " + "; ".join(eng_stance(subject, s) for s in reasons))
    if downside:
        chunks.append(gen_downside_intro(decision) + " " + "; ".join(eng_stance(subject, s) for s in downside))

    text = "\n".join(chunks) if chunks else "No explicit rationale available."
    if stream is not None:
        stream.write(text)
    return text
