GEN_FILES = [
    "bill_english",
    "clusters",
    "combine",
    "context",
    "downside",
    "english",
    "explain",
    "generics",
    "gen_utils",
    "nouns",
    "np",
    "preamble",
    "rels",
    "specials_gen",
    "verbs",
    "vp",
]


def init_gen():
    return {
        "modules": GEN_FILES,
        "status": "initialized",
    }
