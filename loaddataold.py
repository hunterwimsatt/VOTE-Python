from __future__ import annotations

from loaddata import legacy_loaddata_manifest, load_vote_data


def loaddataold_manifest() -> list[str]:
    return legacy_loaddata_manifest()


def load_vote_data_old(*args, **kwargs):
    return load_vote_data(*args, **kwargs)
