import random


context = None
_pick_mode = None

plural_alist = {
    "person": "people",
    "man": "men",
    "woman": "women",
    "child": "children",
    "mouse": "mice",
}

np_table = {}

norm = "NORM"
human = "HUMAN"
self_symbol = "SELF"
record = "RECORD"

regular_verb_alist = {}
regular_e_verb_alist = {}
irregular_tense_alist = {
    "be": {
        "past": "was",
        "past_plur": "were",
        "past_participle": "been",
        "gerund": "being",
        "third": "is",
        "first_sing": "am",
        "plur": "are",
        "second": "are",
    },
    "have": {"past": "had", "past_participle": "had", "gerund": "having", "third": "has"},
    "do": {"past": "did", "past_participle": "done", "gerund": "doing", "third": "does"},
}
regular_s_verb_alist = {}
regular_y_verb_alist = {}

siblings = []
vp = None
pronoun_alist = {
    ("3", "SING", "MALE", "NOM"): "he",
    ("3", "SING", "FEMALE", "NOM"): "she",
    ("3", "SING", "NEUTER", "NOM"): "it",
    ("3", "PLUR", "ANY", "NOM"): "they",
    ("3", "SING", "MALE", "ACC"): "him",
    ("3", "SING", "FEMALE", "ACC"): "her",
    ("3", "SING", "NEUTER", "ACC"): "it",
    ("3", "PLUR", "ANY", "ACC"): "them",
    ("3", "SING", "MALE", "POSS"): "his",
    ("3", "SING", "FEMALE", "POSS"): "her",
    ("3", "SING", "NEUTER", "POSS"): "its",
    ("3", "PLUR", "ANY", "POSS"): "their",
}

bill_np = None
issue_np = None


def set_pick_mode(mode):
    """Set deterministic mode for gen_pick_one (e.g., 'first' or None)."""
    global _pick_mode
    _pick_mode = mode


def gen_pick_one(*choices):
    if not choices:
        return None
    if _pick_mode == "first":
        return choices[0]
    return random.choice(list(choices))
