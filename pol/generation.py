from gen.explain import explain_to_audience


def generate_decision_explanation(decision, audience=None):
    try:
        return explain_to_audience(decision, audience)
    except Exception as exc:
        member = getattr(getattr(decision, "member", None), "name", getattr(decision, "member", "Unknown"))
        bill = getattr(getattr(decision, "bill", None), "bnumber", getattr(decision, "bill", "Unknown"))
        result = getattr(decision, "result", None)
        return f"Decision summary: {member} on {bill} -> {result}. (Generation fallback: {exc})"
