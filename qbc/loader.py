import json
from pathlib import Path

from qbc.models import Agent, Datum, Option, Preference, Quantity


def _default_data_dir(repo_root: Path | None = None):
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    return root / "qbc" / "data"


def _read_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_qbc_data(repo_root: Path | None = None):
    data_dir = _default_data_dir(repo_root)

    quantity_doc = _read_json(data_dir / "quantity.json")
    option_doc = _read_json(data_dir / "option.json")
    agent_doc = _read_json(data_dir / "agent.json")

    quantities = [
        Quantity(
            symbol=row.get("symbol"),
            name=row.get("name", ""),
            importance=row.get("importance"),
            norm=row.get("norm"),
            synonyms=row.get("synonyms", []),
            dimension=row.get("dimension", []),
            formula=row.get("formula", []),
            status=row.get("status", "Active"),
            date_open=row.get("date_open"),
        )
        for row in quantity_doc.get("quantity", [])
    ]

    options = []
    for row in option_doc.get("option", []):
        data = [
            Datum(
                issue=item.get("issue", ""),
                value=item.get("value"),
                source=item.get("source", ""),
                source_db=item.get("source_db", ""),
            )
            for item in row.get("data", [])
        ]
        options.append(
            Option(
                symbol=row.get("symbol"),
                name=row.get("name", ""),
                importance=row.get("importance"),
                data=data,
                status=row.get("status", "Active"),
                date_open=row.get("date_open"),
            )
        )

    agents = []
    for row in agent_doc.get("agent", []):
        preferences = [
            Preference(
                issue=item.get("issue", ""),
                polarity=item.get("polarity", ""),
                importance=item.get("importance", ""),
                source=item.get("source", ""),
                source_db=item.get("source_db", ""),
            )
            for item in row.get("preferences", [])
        ]
        agents.append(
            Agent(
                symbol=row.get("symbol"),
                name=row.get("name", ""),
                importance=row.get("importance"),
                english=row.get("english"),
                preferences=preferences,
                status=row.get("status", "Active"),
                date_open=row.get("date_open"),
            )
        )

    return {
        "quantity": quantities,
        "option": options,
        "agent": agents,
    }
