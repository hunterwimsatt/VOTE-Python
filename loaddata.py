from __future__ import annotations

from db.data_loaders import initialize_system
from db.translate_votedata import translate_lisp_votedata


LEGACY_DATA_LOAD_ORDER = [
    "db/data/bill",
    "db/data/bill0",
    "db/data/bill1",
    "db/data/bill2",
    "db/data/group",
    "db/data/group0",
    "db/data/group1",
    "db/data/group2",
    "db/data/group3",
    "db/data/group4",
    "db/data/issue",
    "db/data/issue0",
    "db/data/issue1",
    "db/data/issue2",
    "db/data/issue3",
    "db/data/issue4",
    "db/data/issue5",
    "db/data/issue6",
    "db/data/issue7",
    "db/data/issue8",
    "db/data/issue9",
    "db/data/member",
    "db/data/member0",
    "db/data/member1",
    "db/data/member2",
    "db/data/member3",
    "db/data/strategy",
    "db/data/strategy0",
    "db/data/strategy1",
]


def legacy_loaddata_manifest() -> list[str]:
    return list(LEGACY_DATA_LOAD_ORDER)


def load_vote_data(data_directory: str | None = None, include_votedata: bool = True):
    if include_votedata:
        translate_lisp_votedata()
    return initialize_system(data_directory=data_directory)
