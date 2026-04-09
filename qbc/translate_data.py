import json
import re
from pathlib import Path
from typing import Any


def _parse_date(value: str):
    match = re.search(r"\(list->date '\((\d+)\s+(\d+)\s+(\d+)\)\)", value)
    if not match:
        return None
    return [int(match.group(1)), int(match.group(2)), int(match.group(3))]


def _parse_list_expr(value: str):
    value = value.strip()
    if not value.startswith("(list"):
        return value

    inner = value[len("(list") :].strip()
    if inner.endswith(")"):
        inner = inner[:-1].strip()

    tokens = re.findall(r"'([A-Za-z0-9\-\+/\.]+)|([-]?[0-9]+\.?[0-9]*)", inner)
    out = []
    for symbol, number in tokens:
        if symbol:
            out.append(symbol)
        elif number:
            out.append(float(number) if "." in number else int(number))
    return out


def _parse_field_value(field: str, value: str):
    field = field.lower().replace("-", "_")
    value = value.strip()

    if field == "date_open":
        return _parse_date(value)

    if field in {"name", "english", "status"} and value.startswith('"'):
        return re.sub(r'^"|"$', "", value)

    if field in {"importance", "norm"} and value.startswith("'"):
        return value[1:]

    if field in {"synonyms", "dimension", "formula", "isa"} and value.startswith("(list"):
        return _parse_list_expr(value)

    if value.startswith("'"):
        return value[1:]
    if value.startswith('"'):
        return re.sub(r'^"|"$', "", value)
    return value


def _parse_preferences(value: str):
    result = []
    for pref in re.findall(r"\(init-preference\s+'\((.*?)\)\)", value, flags=re.S):
        tokens = re.findall(r"[A-Za-z0-9&\-\./]+", pref)
        if len(tokens) >= 5:
            result.append(
                {
                    "issue": tokens[0],
                    "polarity": tokens[1],
                    "importance": tokens[2],
                    "source": tokens[3],
                    "source_db": tokens[4],
                }
            )
    return result


def _parse_option_data(value: str):
    result = []
    for datum in re.findall(r"\(init-datum\s+'\((.*?)\)\)", value, flags=re.S):
        tokens = re.findall(r"[A-Za-z0-9&\-\./]+", datum)
        if len(tokens) >= 4:
            value_tok: Any
            try:
                value_tok = float(tokens[1]) if "." in tokens[1] else int(tokens[1])
            except ValueError:
                value_tok = tokens[1]

            result.append(
                {
                    "issue": tokens[0],
                    "value": value_tok,
                    "source": tokens[2],
                    "source_db": tokens[3],
                }
            )
    return result


def _parse_items(path: Path, kind: str):
    text = path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.findall(
        r"\(defvar\s+([A-Z0-9]+)\)\s*\(prog1\s*\(setf\s+\1\s+\(make-instance\s+'[A-Z]+\)\)(.*?)\)\s*\(insert-item",
        text,
        flags=re.S,
    )

    items = []
    for symbol, body in blocks:
        item = {"symbol": symbol, "kind": kind}
        field_rows = re.findall(
            r"\(setf\s+\(slot-value\s+"
            + re.escape(symbol)
            + r"\s+'([A-Z\-]+)\)\s+(.+?)\)\s*(?=\(setf\s+\(slot-value\s+"
            + re.escape(symbol)
            + r"\s+'|\Z)",
            body,
            flags=re.S,
        )

        for field_raw, value_raw in field_rows:
            field = field_raw.lower().replace("-", "_")
            if field == "preferences":
                item[field] = _parse_preferences(value_raw)
            elif field == "data":
                item[field] = _parse_option_data(value_raw)
            else:
                item[field] = _parse_field_value(field, value_raw)

        items.append(item)
    return items


def translate_lisp_qbc_data(repo_root: Path | None = None):
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    src = root / "lisp" / "qbc" / "data"
    out = root / "qbc" / "data"
    out.mkdir(parents=True, exist_ok=True)

    quantity = _parse_items(src / "quantity", "quantity")
    option = _parse_items(src / "option", "option")
    agent = _parse_items(src / "agent", "agent")

    (out / "quantity.json").write_text(json.dumps({"quantity": quantity}, indent=2), encoding="utf-8")
    (out / "option.json").write_text(json.dumps({"option": option}, indent=2), encoding="utf-8")
    (out / "agent.json").write_text(json.dumps({"agent": agent}, indent=2), encoding="utf-8")

    meta = {
        "source": "lisp/qbc/data",
        "counts": {
            "quantity": len(quantity),
            "option": len(option),
            "agent": len(agent),
        },
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(translate_lisp_qbc_data())
