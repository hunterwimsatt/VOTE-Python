from gen.explain import explain_to_audience
from gen.preamble import preamble


def render_decision_text(decision, audience=None):
    pre = preamble(decision)
    body = explain_to_audience(decision, audience)
    return f"{pre}\n\n{body}"
