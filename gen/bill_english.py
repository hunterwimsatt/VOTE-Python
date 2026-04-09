from gen.english import english_issue_phrase


def fix_latex_dollar(text):
    return str(text or "").replace("$", "\\$")


def say_bill_pc(bill_id, stream=None):
    text = f"pros and cons of bill {bill_id}"
    if stream is not None:
        stream.write(text)
    return text


def say_bill_side(bill, side, reasons, stream=None):
    bill_name = getattr(bill, "bnumber", None) or getattr(bill, "name", None) or str(bill)
    side_phrase = "for" if str(side).upper() in {"FOR", "PRO"} else "against"
    text = f"vote {side_phrase} {bill_name}: {', '.join(map(str, reasons)) if reasons else 'no explicit reasons'}"
    if stream is not None:
        stream.write(text)
    return text
