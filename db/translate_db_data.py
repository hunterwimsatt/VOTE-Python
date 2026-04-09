import json
from pathlib import Path
from typing import Any


def _tokenize_lisp(text: str) -> list[str]:
    tokens: list[str] = []
    index = 0
    length = len(text)

    while index < length:
        char = text[index]

        if char.isspace():
            index += 1
            continue

        if char == ";":
            while index < length and text[index] not in "\r\n":
                index += 1
            continue

        if char in "()'":
            tokens.append(char)
            index += 1
            continue

        if char == '"':
            start = index
            index += 1
            escaped = False
            while index < length:
                current = text[index]
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == '"':
                    index += 1
                    break
                index += 1
            tokens.append(text[start:index])
            continue

        start = index
        while index < length and not text[index].isspace() and text[index] not in "()'\";":
            index += 1
        tokens.append(text[start:index])

    return tokens


def _read_expr(tokens: list[str], cursor: int = 0) -> tuple[Any, int]:
    token = tokens[cursor]

    if token == "(":
        values: list[Any] = []
        cursor += 1
        while cursor < len(tokens) and tokens[cursor] != ")":
            node, cursor = _read_expr(tokens, cursor)
            values.append(node)
        if cursor >= len(tokens):
            raise ValueError("Unbalanced parentheses while parsing Lisp input")
        return values, cursor + 1

    if token == "'":
        quoted, next_cursor = _read_expr(tokens, cursor + 1)
        return ["quote", quoted], next_cursor

    return token, cursor + 1


def _parse_forms(text: str) -> list[Any]:
    tokens = _tokenize_lisp(text)
    forms: list[Any] = []
    cursor = 0
    while cursor < len(tokens):
        node, cursor = _read_expr(tokens, cursor)
        forms.append(node)
    return forms


def _symbol_eq(value: Any, target: str) -> bool:
    return isinstance(value, str) and value.lower() == target.lower()


def _to_number_if_possible(value: str) -> Any:
    if isinstance(value, str) and value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    try:
        return int(value)
    except Exception:
        try:
            return float(value)
        except Exception:
            return value


def _value_from_expr(expr: Any) -> Any:
    if isinstance(expr, list):
        if not expr:
            return []

        op = expr[0]

        if _symbol_eq(op, "quote") and len(expr) == 2:
            quoted = expr[1]
            if isinstance(quoted, list):
                return [_value_from_expr(item) for item in quoted]
            if _symbol_eq(quoted, "T"):
                return True
            if _symbol_eq(quoted, "NIL"):
                return None
            return _to_number_if_possible(quoted)

        if _symbol_eq(op, "list->date") and len(expr) >= 2:
            return _value_from_expr(expr[1])

        if _symbol_eq(op, "list"):
            return [_value_from_expr(item) for item in expr[1:]]

        if (_symbol_eq(op, "init-stance") or _symbol_eq(op, "init-relation")) and len(expr) >= 2:
            return _value_from_expr(expr[1])

        return [_value_from_expr(item) for item in expr]

    return _to_number_if_possible(expr)


def _extract_quoted_symbol(expr: Any) -> str | None:
    if isinstance(expr, list) and len(expr) == 2 and _symbol_eq(expr[0], "quote") and isinstance(expr[1], str):
        return expr[1]
    return None


def _field_name(raw_field: str) -> str:
    return raw_field.lower().replace("-", "_")


def _parse_aliases(form: list[Any]) -> dict[str, Any] | None:
    if not (isinstance(form, list) and len(form) >= 3 and _symbol_eq(form[0], "setf")):
        return None

    target = form[1]
    if not (isinstance(target, list) and len(target) >= 2 and _symbol_eq(target[0], "db-aliases")):
        return None

    raw_aliases = _value_from_expr(form[2])
    aliases: dict[str, Any] = {}
    if isinstance(raw_aliases, list):
        for alias_entry in raw_aliases:
            if isinstance(alias_entry, list) and alias_entry:
                key = str(alias_entry[0])
                if len(alias_entry) == 2:
                    aliases[key] = alias_entry[1]
                else:
                    aliases[key] = alias_entry[1:]
    return aliases


def _parse_prog1_item(form: list[Any]) -> dict[str, Any] | None:
    if not (isinstance(form, list) and len(form) >= 2 and _symbol_eq(form[0], "prog1")):
        return None

    item: dict[str, Any] = {}

    for statement in form[1:]:
        if not (isinstance(statement, list) and len(statement) >= 3 and _symbol_eq(statement[0], "setf")):
            continue

        target = statement[1]
        value = statement[2]

        if isinstance(target, list) and len(target) >= 3 and _symbol_eq(target[0], "slot-value"):
            raw_field = _extract_quoted_symbol(target[2])
            if raw_field:
                item[_field_name(raw_field)] = _value_from_expr(value)

    if "symbol" not in item:
        return None
    return item


def _plural_key(dataset: str) -> str:
    if dataset.endswith("y"):
        return f"{dataset[:-1]}ies"
    return f"{dataset}s"


def translate_db_dataset(dataset: str, root: Path) -> dict[str, Any]:
    source_dir = root / "lisp" / "db" / "data"
    output_dir = root / "db" / "data"
    output_dir.mkdir(parents=True, exist_ok=True)

    source_text = (source_dir / dataset).read_text(encoding="utf-8", errors="ignore")
    forms = _parse_forms(source_text)

    aliases: dict[str, Any] = {}
    items: list[dict[str, Any]] = []

    for form in forms:
        parsed_aliases = _parse_aliases(form) if isinstance(form, list) else None
        if parsed_aliases is not None:
            aliases = parsed_aliases
            continue

        parsed_item = _parse_prog1_item(form) if isinstance(form, list) else None
        if parsed_item:
            items.append(parsed_item)

    compile_date = None
    update_path = source_dir / f"{dataset}.upd"
    if update_path.exists():
        update_forms = _parse_forms(update_path.read_text(encoding="utf-8", errors="ignore"))
        for form in update_forms:
            if isinstance(form, list) and len(form) >= 3 and _symbol_eq(form[0], "setf"):
                target = form[1]
                if isinstance(target, list) and target and _symbol_eq(target[0], "DB-COMPILE-DATE"):
                    compile_date = _value_from_expr(form[2])
                    break

    payload = {
        "aliases": aliases,
        _plural_key(dataset): items,
        "compile_date": compile_date,
        "source": {
            "datafile": f"lisp/db/data/{dataset}",
            "updatefile": f"lisp/db/data/{dataset}.upd",
            "loadfile": f"lisp/db/data/{dataset}.load",
        },
        "counts": {
            "items": len(items),
        },
    }

    output_file = output_dir / f"{dataset}.json"
    output_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return {
        "dataset": dataset,
        "output": str(output_file),
        "count": len(items),
    }


def translate_db_data(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    datasets = ["bill", "group"]
    translated = [translate_db_dataset(dataset, root) for dataset in datasets]

    meta = {
        "source": "lisp/db/data",
        "datasets": translated,
    }
    (root / "db" / "data" / "db_data_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(translate_db_data())
