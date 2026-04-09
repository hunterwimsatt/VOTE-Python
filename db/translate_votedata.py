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


def _to_int_if_numeric(value: str) -> Any:
    try:
        return int(value)
    except ValueError:
        return value


def _symbol_eq(value: Any, target: str) -> bool:
    return isinstance(value, str) and value.lower() == target.lower()


def _symbol_startswith(value: Any, prefix: str) -> bool:
    return isinstance(value, str) and value.lower().startswith(prefix.lower())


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
            if isinstance(quoted, str) and quoted.startswith('"') and quoted.endswith('"'):
                return quoted[1:-1]
            return _to_int_if_numeric(quoted)

        if _symbol_eq(op, "intern-date") and len(expr) >= 2:
            date_expr = expr[1]
            if (
                isinstance(date_expr, list)
                and len(date_expr) == 2
                and _symbol_eq(date_expr[0], "quote")
                and isinstance(date_expr[1], list)
            ):
                return [_to_int_if_numeric(part) for part in date_expr[1]]

        if _symbol_eq(op, "list"):
            return [_value_from_expr(item) for item in expr[1:]]

        return [_value_from_expr(item) for item in expr]

    if isinstance(expr, str) and expr.startswith('"') and expr.endswith('"'):
        return expr[1:-1]

    return _to_int_if_numeric(expr)


def _extract_symbol(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        if len(value) == 2 and _symbol_eq(value[0], "quote") and isinstance(value[1], str):
            return value[1]
        for item in value:
            result = _extract_symbol(item)
            if result:
                return result
    return None


def _field_name(raw_field: str, db_name: str) -> str:
    prefix = f"{db_name}-"
    if raw_field.lower().startswith(prefix.lower()):
        raw_field = raw_field[len(prefix) :]
    elif "-" in raw_field:
        raw_field = raw_field.split("-", 1)[1]
    return raw_field.lower().replace("-", "_")


def _parse_block(form: list[Any], db_name: str) -> dict[str, Any] | None:
    if not form or not _symbol_eq(form[0], "block0") or len(form) < 2:
        return None

    init_form = form[1]
    if not isinstance(init_form, list) or len(init_form) < 2:
        return None

    symbol = init_form[1]
    if not isinstance(symbol, str):
        return None

    item: dict[str, Any] = {"symbol": symbol}

    for statement in form[2:]:
        if not (isinstance(statement, list) and len(statement) >= 3 and _symbol_eq(statement[0], "set")):
            continue

        target = statement[1]
        value_expr = statement[2]
        if isinstance(target, list) and target:
            raw_field = target[0]
            if isinstance(raw_field, str):
                item[_field_name(raw_field, db_name)] = _value_from_expr(value_expr)

    return item


def _parse_datafile_forms(forms: list[Any]) -> dict[str, Any]:
    herald = None
    db_name = None
    items: list[dict[str, Any]] = []

    for form in forms:
        if not isinstance(form, list) or not form:
            continue

        if _symbol_eq(form[0], "herald") and len(form) >= 2:
            herald = form[1]
            continue

        if _symbol_eq(form[0], "block0"):
            if db_name is None and len(form) >= 2 and isinstance(form[1], list):
                init_form = form[1]
                if len(init_form) >= 3 and isinstance(init_form[2], list) and init_form[2]:
                    maker = init_form[2][0]
                    if _symbol_startswith(maker, "make-"):
                        db_name = str(maker).split("-", 1)[1]
            if db_name:
                parsed_item = _parse_block(form, db_name)
                if parsed_item:
                    items.append(parsed_item)

    if db_name is None:
        raise ValueError("Could not determine database kind from datafile blocks")

    return {
        "herald": herald,
        "db_name": db_name,
        "items": items,
    }


def _parse_update_forms(forms: list[Any], db_name: str) -> dict[str, Any]:
    compile_date = None
    operations: list[dict[str, Any]] = []

    for form in forms:
        if not isinstance(form, list) or not form:
            continue

        if _symbol_eq(form[0], "set") and len(form) >= 3:
            target = form[1]
            if isinstance(target, list) and target and _symbol_eq(target[0], "db-COMPILE-DATE"):
                compile_date = _value_from_expr(form[2])
            continue

        if _symbol_eq(form[0], "remove-item"):
            remove_symbol = _extract_symbol(form[2]) if len(form) >= 3 else None
            if remove_symbol:
                operations.append({"op": "remove", "symbol": remove_symbol})
            continue

        if _symbol_eq(form[0], "block0"):
            updated_item = _parse_block(form, db_name)
            if updated_item:
                operations.append({"op": "upsert", "item": updated_item})

    return {"compile_date": compile_date, "operations": operations}


def _apply_operations(base_items: list[dict[str, Any]], operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered: dict[str, dict[str, Any]] = {item["symbol"]: dict(item) for item in base_items if "symbol" in item}

    for operation in operations:
        op_type = operation.get("op")
        if op_type == "remove":
            symbol = operation.get("symbol")
            if symbol in ordered:
                del ordered[symbol]
        elif op_type == "upsert":
            item = operation.get("item")
            if isinstance(item, dict) and "symbol" in item:
                ordered[item["symbol"]] = dict(item)

    return list(ordered.values())


def _parse_load_target(forms: list[Any]) -> str | None:
    for form in forms:
        if isinstance(form, list) and len(form) >= 2 and _symbol_eq(form[0], "load"):
            target = _value_from_expr(form[1])
            if isinstance(target, str):
                return target
    return None


def _translate_dataset(dataset: str, source_dir: Path, output_dir: Path) -> dict[str, Any]:
    base_path = source_dir / dataset
    base0_path = source_dir / f"{dataset}0"
    load_path = source_dir / f"{dataset}.load"
    update_path = source_dir / f"{dataset}.upd"

    base_forms = _parse_forms(base_path.read_text(encoding="utf-8", errors="ignore"))
    base_data = _parse_datafile_forms(base_forms)

    base0_forms = _parse_forms(base0_path.read_text(encoding="utf-8", errors="ignore"))
    base0_data = _parse_datafile_forms(base0_forms)

    update_forms = _parse_forms(update_path.read_text(encoding="utf-8", errors="ignore"))
    update_data = _parse_update_forms(update_forms, base_data["db_name"])

    load_forms = _parse_forms(load_path.read_text(encoding="utf-8", errors="ignore"))
    load_target = _parse_load_target(load_forms)

    final_items = _apply_operations(base_data["items"], update_data["operations"])

    if dataset == "district":
        root_key = "districts"
    else:
        root_key = f"{dataset}s"

    output_payload = {
        root_key: final_items,
        "source": {
            "datafile": f"lisp/votedata/{dataset}",
            "datafile0": f"lisp/votedata/{dataset}0",
            "updatefile": f"lisp/votedata/{dataset}.upd",
            "loadfile": f"lisp/votedata/{dataset}.load",
            "load_target": load_target,
        },
        "compile_date": update_data["compile_date"],
        "counts": {
            "base": len(base_data["items"]),
            "base0": len(base0_data["items"]),
            "final": len(final_items),
        },
    }

    output_path = output_dir / f"{dataset}.json"
    output_path.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")

    return {
        "dataset": dataset,
        "db_name": base_data["db_name"],
        "output": str(output_path),
        "counts": output_payload["counts"],
        "compile_date": output_payload["compile_date"],
    }


def translate_lisp_votedata(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root else Path(__file__).resolve().parents[1]
    source_dir = root / "lisp" / "votedata"
    output_dir = root / "db" / "data"
    output_dir.mkdir(parents=True, exist_ok=True)

    datasets = ["district", "vp"]
    translated = [_translate_dataset(dataset, source_dir, output_dir) for dataset in datasets]

    meta = {
        "source": "lisp/votedata",
        "datasets": translated,
    }
    (output_dir / "votedata_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    print(translate_lisp_votedata())
