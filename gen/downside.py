from gen.combine import combine_stances, create_sibling_np
from gen.english import eng_stance
from gen.nouns import gen_np, gen_pronoun
from gen.np import gen_norm_np
from gen.specials_gen import gen_pick_one
from gen.verbs import gen_verb


def gen_record_np(member):
    pronoun = gen_pronoun(member, "poss")
    return gen_pick_one(
        "the record",
        f"{pronoun} record",
        f"{pronoun} voting record",
    )


def gen_downside_intro(decision):
    member = getattr(decision, "member", None)
    verb = gen_pick_one("realize", "understand", "recognize", "know", "appreciate", "see")
    return (
        f"{gen_pick_one('However', 'Still', 'But', 'Even so', 'At the same time')}, "
        f"{gen_np(member, 'subj')} {gen_verb(member, verb, tense='present')} that"
    )


def gen_downside_record_intro(decision):
    member = getattr(decision, "member", None)
    verb = gen_pick_one("note", "believe", "assert", "affirm", "declare", "maintain")
    return (
        f"{gen_pick_one('However', 'Still', 'But', 'Even so', 'At the same time')}, "
        f"{gen_np(member, 'subj')} {gen_verb(member, verb, tense='present')} that"
    )


def english_record_pro(subject, stance):
    return eng_stance(subject, stance)


def english_record_con(subject, stance):
    return eng_stance(subject, stance)


def _flatten_reason(reason):
    if isinstance(reason, list) and reason:
        if isinstance(reason[0], list):
            return reason[0]
        return reason
    return reason


def _stance_source_db(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 4:
        return str(stance[4]).upper()
    return str(getattr(stance, "source_db", "") or "").upper()


def _stance_source(stance):
    if isinstance(stance, (list, tuple)) and len(stance) > 3:
        return stance[3]
    return getattr(stance, "source", None)


def _resolve_group(decision, token):
    manager = getattr(decision, "manager", None)
    if not manager or not token:
        return token
    groups_db = manager.databases.get("GROUPS") if manager else None
    if not groups_db:
        return token
    token_upper = str(token).upper()
    for group in groups_db.all_items:
        keys = {
            str(getattr(group, "symbol", "") or "").upper(),
            str(getattr(group, "name", "") or "").upper(),
        }
        synonyms = getattr(group, "synonyms_list", getattr(group, "synonyms", [])) or []
        keys.update(str(s).upper() for s in synonyms if s)
        if token_upper in keys:
            return group
    return token


def _capitalize_one(sentence):
    """Mirror Lisp capitalize-one: capitalise the first alphabetic character."""
    if not sentence:
        return sentence
    for i, ch in enumerate(sentence):
        if ch.isalpha():
            return sentence[:i] + ch.upper() + sentence[i + 1 :]
    return sentence


def _format_paragraph(sentences, width=60):
    """
    Mirror Lisp paragraph (utils/ionew.lisp): each input sentence is capitalised,
    sentences are concatenated with two trailing spaces, and the result is word-
    wrapped at ``width`` columns with the wrap break occurring at whitespace.
    """
    pieces = []
    for s in sentences:
        if s is None:
            continue
        s = str(s).strip()
        if not s:
            continue
        pieces.append(_capitalize_one(s))
    if not pieces:
        return ""
    text = "  ".join(pieces) + "  "

    # Word-wrap with explicit break support: the LISP version wraps the
    # *next* word once the cursor passes column ``width``.
    out_lines = []
    i = 0
    n = len(text)
    while i < n:
        end = min(i + width, n)
        if end >= n:
            out_lines.append(text[i:].rstrip())
            break
        # Walk forward until the next whitespace and break there.
        brk = end
        while brk < n and not text[brk].isspace():
            brk += 1
        out_lines.append(text[i:brk].rstrip())
        # Skip any whitespace characters at the break point.
        while brk < n and text[brk].isspace():
            brk += 1
        i = brk
    return "\n".join(out_lines)


def english_rationale(decision, stream=None):
    subject = getattr(decision, "member", None)
    reasons = getattr(decision, "reason", []) or []
    downside = getattr(decision, "downside", []) or []
    downside_record = getattr(decision, "downside_record", []) or []

    paragraphs = []  # list of paragraph strings (possibly multi-line)

    preamble_text = getattr(decision, "explanation_preamble", None)
    preamble_sentences = []
    if preamble_text:
        preamble_sentences = [s.strip() for s in str(preamble_text).split("\n") if s.strip()]

    # Para 1: preamble (verdict) on its own paragraph.
    if preamble_sentences:
        paragraphs.append(_format_paragraph(preamble_sentences[:1]))

    # Para 2: any extra preamble sentences (e.g. "After careful analysis...")
    if len(preamble_sentences) > 1:
        paragraphs.append(_format_paragraph(preamble_sentences[1:]))

    # Para 3: positive reasons.
    reason_sentences = []
    if reasons:
        for reason in reasons:
            flattened = _flatten_reason(reason)
            reason_sentences.append(eng_stance(subject, flattened, decision=decision))
    if reason_sentences:
        paragraphs.append(_format_paragraph(reason_sentences))

    # Para 4: downsides.
    if downside:
        intro = gen_downside_intro(decision)
        reason_list = []
        for reason in downside:
            flattened = _flatten_reason(reason)
            if isinstance(flattened, list) and flattened and isinstance(flattened[0], (list, tuple)):
                flattened = combine_stances(flattened)
            if isinstance(flattened, list) and flattened and isinstance(flattened[0], (list, tuple)):
                flattened = flattened[0]
            source_db = _stance_source_db(flattened)
            if source_db == "BILL":
                speaker = gen_record_np(subject)
            elif source_db == "MEMBER":
                speaker = subject
            elif source_db == "ISSUE":
                speaker = gen_norm_np()
            elif source_db == "GROUP":
                speaker = (
                    create_sibling_np(flattened)
                    if getattr(flattened, "siblings", None)
                    else _resolve_group(decision, _stance_source(flattened))
                )
            else:
                speaker = gen_norm_np()
            reason_list.append(eng_stance(speaker, flattened, decision=decision))
        if reason_list:
            sentences = [f"{intro} {reason_list[0]}"] + reason_list[1:]
            paragraphs.append(_format_paragraph(sentences))

    # Para 5: downside-record.
    if downside_record:
        intro = gen_downside_record_intro(decision)
        reason_list = []
        for r in downside_record:
            reason_list.append(eng_stance(gen_record_np(subject), r, decision=decision))
        if reason_list:
            sentences = [f"{intro} {reason_list[0]}"] + reason_list[1:]
            paragraphs.append(_format_paragraph(sentences))

    text = "\n".join(p for p in paragraphs if p)
    text = "English rationale:\n" + text if text else "English rationale:"
    if stream is not None:
        stream.write(text)
    return text
