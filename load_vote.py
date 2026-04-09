from __future__ import annotations

import platform
from pathlib import Path
from typing import Any

from db.translate_votedata import translate_lisp_votedata
from load_utils import load_utils
from loaddata import load_vote_data


def detect_implementation_type() -> str:
    implementation = platform.python_implementation().upper()
    if implementation in {"CPYTHON", "PYPY"}:
        return implementation
    return "UNKNOWN"


def name_directory(root: str | Path, sub: str) -> Path:
    return Path(root) / sub


def init_pol(data_directory: str | None = None) -> Any:
    manager = load_vote_data(data_directory=data_directory, include_votedata=True)
    return manager


def load_vote(root: str | Path | None = None, data_directory: str | None = None) -> Any:
    vote_root = Path(root) if root else Path(__file__).resolve().parent
    _ = {
        "utils": name_directory(vote_root, "utils"),
        "db": name_directory(vote_root, "db"),
        "pol": name_directory(vote_root, "pol"),
        "gen": name_directory(vote_root, "gen"),
        "qbc": name_directory(vote_root, "qbc"),
    }

    load_utils()
    translate_lisp_votedata(vote_root)
    manager = load_vote_data(data_directory=data_directory, include_votedata=False)
    manager.implementation_type = detect_implementation_type()
    manager.vote_root = vote_root
    return manager


if __name__ == "__main__":
    vote_manager = load_vote()
    print(f"Loaded VOTE manager with databases: {sorted(vote_manager.databases.keys())}")
