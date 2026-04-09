import re
from collections import Counter


def process_punctuation(text):
    text = re.sub(r"[^\w\s-]", " ", str(text))
    return " ".join(text.split())


def list_of_strings_to_list(values):
    words = []
    for value in values:
        words.extend(process_punctuation(value).upper().split())
    return words


def match_one_word_with_issues(word, issues):
    target = str(word).upper()
    matches = []
    for issue in issues:
        name = str(getattr(issue, "name", "")).upper()
        synonyms = [str(x).upper() for x in getattr(issue, "synonyms_list", getattr(issue, "synonyms", [])) or []]
        if target in name.split() or target in synonyms:
            matches.append(issue)
    return matches


def match_with_issues(word_list, issues):
    matches = []
    for word in word_list:
        matches.extend(match_one_word_with_issues(word, issues))
    return matches


def most_frequent(values):
    if not values:
        return None
    counts = Counter(values)
    return counts.most_common(1)[0][0]


def extract_bill_issues(word_list, issues):
    matched = match_with_issues(word_list, issues)
    return sorted({getattr(issue, "symbol", getattr(issue, "name", issue)) for issue in matched})


def infer_bill_stances(bill, issues, oppose=False):
    issue_ids = getattr(bill, "issues", []) or []
    issue_symbols = {str(i).upper() for i in issue_ids}
    matched = [i for i in issues if str(getattr(i, "symbol", "")).upper() in issue_symbols or str(getattr(i, "name", "")).upper() in issue_symbols]

    pro = []
    con = []
    for issue in matched:
        pro.extend(getattr(issue, "pro_stances", []) or [])
        con.extend(getattr(issue, "con_stances", []) or [])

    if oppose:
        return con, pro
    return pro, con


def opposing_issue(word_list):
    text = " ".join(str(x).upper() for x in word_list)
    return any(token in text for token in ["NOT", "OPPOSE", "ANTI", "AGAINST"])


def for_to_agn_stance(stance):
    if not isinstance(stance, (list, tuple)) or len(stance) < 2:
        return stance
    swapped = list(stance)
    side = str(swapped[1]).upper()
    swapped[1] = "CON" if side == "PRO" else "PRO"
    return swapped
