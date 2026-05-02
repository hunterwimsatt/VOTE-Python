from gen.english import eng_stance_issue
from gen.nouns import gen_np
from gen.specials_gen import gen_pick_one
from gen.verbs import gen_verb


def _bill_english(bill):
    if not bill:
        return ""
    if hasattr(bill, "get_english"):
        return bill.get_english()
    return getattr(bill, "english", "") or getattr(bill, "name", "") or str(bill)


def pick_vote_phrase(result):
    result = str(result).upper()
    if result == "FOR":
        return gen_pick_one(
            "support",
            "favor",
            ("be", "in favor of"),
            ("be", "backing"),
            ("be", "for"),
            ("vote", "for"),
            "endorse",
            "back",
        )
    if result == "AGN":
        return gen_pick_one(
            ("be", "opposed to"),
            ("be", "against"),
            ("vote", "against"),
            "oppose",
        )
    return gen_pick_one(
        ("be", "undecided about"),
        ("be", "indifferent about"),
        "abstain",
    )


def say_result(decision):
    phrase = pick_vote_phrase(getattr(decision, "result", None))
    verb = phrase if isinstance(phrase, str) else phrase[0]
    extra = "" if isinstance(phrase, str) else f" {phrase[1]}"

    member = getattr(decision, "member", None)
    bill = getattr(decision, "bill", None)
    bill_num = getattr(bill, "bnumber", "") if bill else ""
    bill_eng = _bill_english(bill)

    subject = gen_np(member, "subj")
    verb_text = gen_verb(member, verb, tense="present")
    bill_clause = f" bill {bill_num}, {bill_eng}" if bill_num or bill_eng else ""
    return f"{subject} {verb_text}{extra}{bill_clause}."


def preamble(decision, port=None):
    chunks = [say_result(decision)]

    strat = getattr(decision, "strategy", None)
    preamble_name = str(getattr(strat, "preamble", "") or "").upper()
    func = _PREAMBLE_FUNC_MAP.get(preamble_name)
    if func:
        phrase = func(decision)
        if phrase:
            chunks.append(phrase)

    text = "\n".join(chunks)
    if port is not None:
        port.write(text)
    return text


def preamble_believe_template(decision, string_for, string_agn):
    subj = getattr(decision, "member", None)
    result = str(getattr(decision, "result", "")).upper()
    deep = bool(getattr(decision, "deeper_analysis", False))

    string = string_for
    if string_agn:
        string = string_for if result == "FOR" else string_agn

    if deep:
        string = gen_pick_one(
            "after careful analysis, " + string,
            "after weighing the implications, " + string,
            "after due consideration, " + string,
            "upon reflection, " + string,
        )

    return string.format(subj=gen_np(subj, "subj"), verb=gen_verb(subj, "believe", tense="present"))


def preamble_non_partisan(decision):
    subj = getattr(decision, "member", None)
    mi_credo = getattr(decision, "MI_credo", None)
    stance = mi_credo[1][0] if isinstance(mi_credo, (list, tuple)) and len(mi_credo) > 1 and mi_credo[1] else None
    issue_phrase = eng_stance_issue(stance, decision=decision) if stance else "this issue"
    return (
        f"{gen_np(subj, 'subj')} {gen_verb(subj, 'believe', tense='present')} "
        f"that {issue_phrase} should be a matter of conscience, not partisan politics."
    )


def preamble_not_constitutional(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that provisions of this bill are not constitutional.",
        None,
    )


def preamble_unimportant_bill(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that though provisions of this bill may be controversial, they are not of major concern.",
        None,
    )


def preamble_popular(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this bill to be in the best interests of the people.",
        "{subj} {verb} this bill not to be in the best interests of the people.",
    )


def preamble_inconsistent_constituency(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that sincere people have trouble balancing the tradeoffs presented by this bill.",
        None,
    )


def preamble_balance_the_books(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that the people who disagree with this vote may find reassurance in the record.",
        None,
    )


def preamble_best_for_the_country(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this bill to be in the best interests of the country as a whole.",
        "{subj} {verb} this bill not to be in the best interests of the country as a whole.",
    )


def preamble_change_of_heart(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this vote represents a change of heart.",
        None,
    )


def preamble_inoculation(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this bill deals with issues that are going to continue to be important to the people.",
        None,
    )


def preamble_it_could_not_pass(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this bill had very little chance of passing in any event.",
        None,
    )


def preamble_minimize_adverse_effects(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} the adverse effects of this bill are far outweighed by other issues.",
        "{subj} {verb} the beneficial effects of this bill far outweigh other issues.",
    )


def preamble_mixed_constituency(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} this bill may make some people unhappy, but will be of great benefit to the majority.",
        "{subj} {verb} this bill may make some people happy, but will be of great harm to the majority.",
    )


def preamble_not_good_enough(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that this bill does not go far enough.",
        None,
    )


def preamble_partisan(decision):
    subj = getattr(decision, "member", None)
    party = str(getattr(subj, "party", "")).upper()
    opening = (
        f"{gen_np(subj, 'subj')} {gen_verb(subj, 'be', tense='present')} not going to let "
    )
    if party.startswith("REP"):
        return opening + "those Democrats have their special interests tell us what to do."
    if party.startswith("DEM"):
        return opening + "those rich Republicans tear this country apart."
    return ""


def preamble_shifting_alliances(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that sincere people have honest differences of opinion on this bill.",
        None,
    )


def preamble_simple_consensus(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that the consensus of opinion supports this measure.",
        "{subj} {verb} that the consensus of opinion is opposed to this bill.",
    )


def preamble_unpopular(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that popular opinion supports this measure.",
        "{subj} {verb} that popular opinion is opposed to this bill.",
    )


def preamble_normative(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that this bill accurately reflects the concerns of most people.",
        "{subj} {verb} that this bill fails to reflect the way most people feel.",
    )


def preamble_simple_majority(decision):
    return preamble_believe_template(
        decision,
        "{subj} {verb} that the majority of people support this measure.",
        "{subj} {verb} that the majority of people oppose this bill.",
    )


_PREAMBLE_FUNC_MAP = {
    "PREAMBLE-NON-PARTISAN": preamble_non_partisan,
    "PREAMBLE-NOT-CONSTITUTIONAL": preamble_not_constitutional,
    "PREAMBLE-UNIMPORTANT-BILL": preamble_unimportant_bill,
    "PREAMBLE-POPULAR": preamble_popular,
    "PREAMBLE-INCONSISTENT-CONSTITUENCY": preamble_inconsistent_constituency,
    "PREAMBLE-BALANCE-THE-BOOKS": preamble_balance_the_books,
    "PREAMBLE-BEST-FOR-THE-COUNTRY": preamble_best_for_the_country,
    "PREAMBLE-CHANGE-OF-HEART": preamble_change_of_heart,
    "PREAMBLE-INOCULATION": preamble_inoculation,
    "PREAMBLE-IT-COULD-NOT-PASS": preamble_it_could_not_pass,
    "PREAMBLE-MINIMIZE-ADVERSE-EFFECTS": preamble_minimize_adverse_effects,
    "PREAMBLE-MIXED-CONSTITUENCY": preamble_mixed_constituency,
    "PREAMBLE-NOT-GOOD-ENOUGH": preamble_not_good_enough,
    "PREAMBLE-PARTISAN": preamble_partisan,
    "PREAMBLE-SHIFTING-ALLIANCES": preamble_shifting_alliances,
    "PREAMBLE-SIMPLE-CONSENSUS": preamble_simple_consensus,
    "PREAMBLE-UNPOPULAR": preamble_unpopular,
    "PREAMBLE-NORMATIVE": preamble_normative,
    "PREAMBLE-SIMPLE-MAJORITY": preamble_simple_majority,
}
