import random


def pick_vote_phrase(result):
    result = str(result).upper()
    if result == "FOR":
        return random.choice([
            "I intend to vote for this measure",
            "I will support this bill",
            "My vote is yes",
        ])
    return random.choice([
        "I cannot support this measure",
        "I will vote against this bill",
        "My vote is no",
    ])


def say_result(decision):
    return pick_vote_phrase(getattr(decision, "result", None))


def preamble(decision, port=None):
    text = say_result(decision)
    if port is not None:
        port.write(text)
    return text


def preamble_believe_template(decision, string_for, string_agn):
    result = str(getattr(decision, "result", "")).upper()
    return string_for if result == "FOR" else string_agn


def preamble_non_partisan(decision):
    return preamble_believe_template(decision, "Party labels come second to principle here.", "Party labels come second to principle here.")


def preamble_not_constitutional(decision):
    return "This measure fails constitutional scrutiny."


def preamble_unimportant_bill(decision):
    return "This bill has limited practical impact, so I followed the simplest consensus."


def preamble_popular(decision):
    return "This reflects what my constituents overwhelmingly prefer."


def preamble_inconsistent_constituency(decision):
    return "Constituencies conflict internally, so I prioritized the strongest common thread."


def preamble_balance_the_books(decision):
    return "Fiscal balance and long-term budget health guided this vote."


def preamble_best_for_the_country(decision):
    return "I voted based on the broad national interest."


def preamble_change_of_heart(decision):
    return "New evidence changed my view on this issue."


def preamble_inoculation(decision):
    return "This vote prevents greater downstream harm."


def preamble_it_could_not_pass(decision):
    return "Given expected support levels, this measure was unlikely to pass."


def preamble_minimize_adverse_effects(decision):
    return "I chose the option with the least serious negative consequences."


def preamble_mixed_constituency(decision):
    return "Constituency signals are mixed, so I weighted long-term policy effects."


def preamble_not_good_enough(decision):
    return "The bill falls short of what is needed."


def preamble_partisan(decision):
    return "This vote reflects strategic partisan contrast on high-salience issues."


def preamble_shifting_alliances(decision):
    return "Coalition dynamics shifted, and this vote reflects the new alignment."


def preamble_simple_consensus(decision):
    return "The strongest reasons aligned clearly on one side."


def preamble_unpopular(decision):
    return "This is not the popular position, but it is the right one in this case."


def preamble_normative(decision):
    return "I followed the prevailing normative stance on this issue."


def preamble_simple_majority(decision):
    return "I voted with the majority-weighted evidence."
