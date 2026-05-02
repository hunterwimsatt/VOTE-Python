"""
VOTE - Unified command-line interface for the Python port of Stephen Slade's
LISP vote-simulation system.

Given a Member of Congress and a Bill, this script simulates how the member
would vote and emits one of two output formats:

  * verbose (default) - mirrors the LISP runtime trace (`(vote 'udall 'hr-2978)`)
    with header / "Analyzing alternative positions" / strategy box / decision
    detail block / English rationale.
  * basic (--basic)   - prints only the resolved result, the chosen strategy
    and the English rationale, suitable for downstream tooling.

Examples
--------
    python vote.py UDALL HR-2978
    python vote.py MEMBER.1025 BILL.155 --basic
    python vote.py "Morris K. Udall" "Flag Desecration" --deterministic
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence

from db.data_loaders import initialize_system
from gen.specials_gen import set_pick_mode
from pol.cg import VOTESimulator


BOX_WIDTH = 81  # Matches the LISP runtime (TOP-LEVEL line-length default = 80)


# ---------------------------------------------------------------------------
# Resolution helpers
# ---------------------------------------------------------------------------

def _norm(value: Any) -> str:
    return str(value or "").strip().upper()


def _name_keys(obj: Any) -> set[str]:
    keys: set[str] = set()
    name = _norm(getattr(obj, "name", ""))
    if name:
        keys.add(name)
        last = name.split()[-1] if name.split() else ""
        if last:
            keys.add(last)
    for attr in ("symbol", "lname", "bnumber", "english", "english_short"):
        keys.add(_norm(getattr(obj, attr, "")))
    for attr in ("synonyms_list", "synonyms", "aliases", "keywords"):
        val = getattr(obj, attr, None) or []
        if isinstance(val, (list, tuple)):
            for v in val:
                keys.add(_norm(v))
        elif isinstance(val, str):
            keys.add(_norm(val))
    keys.discard("")
    return keys


def _build_index(items: Iterable[Any]) -> dict[str, Any]:
    index: dict[str, Any] = {}
    for item in items:
        for key in _name_keys(item):
            index.setdefault(key, item)
    return index


def _resolve_one(token: str, items: Iterable[Any], kind: str) -> Any:
    items = list(items)
    index = _build_index(items)
    norm = _norm(token)
    if norm in index:
        return index[norm]
    # Substring fallback: pick the first object whose name/symbol contains the token
    for item in items:
        haystack = " | ".join(_norm(v) for v in _name_keys(item))
        if norm and norm in haystack:
            return item
    raise SystemExit(f"Could not resolve {kind}: {token!r}")


def resolve(manager: Any, member_token: str, bill_token: str) -> tuple[Any, Any]:
    members = manager.databases["MEMBERS"].all_items
    bills = manager.databases["BILLS"].all_items
    member = _resolve_one(member_token, members, "member")
    bill = _resolve_one(bill_token, bills, "bill")
    return member, bill


# ---------------------------------------------------------------------------
# Box helpers (mirror LISP indent-box / center-box)
# ---------------------------------------------------------------------------

def _border_line() -> str:
    return "*" * BOX_WIDTH


def _box_line(text: str = "") -> str:
    inner = BOX_WIDTH - 2
    body = text.ljust(inner)
    if len(body) > inner:
        body = body[:inner]
    return f"*{body}*"


def _centered_box_line(text: str) -> str:
    inner = BOX_WIDTH - 2
    text = str(text)
    if len(text) > inner:
        return f"*{text[:inner]}*"
    pad = inner - len(text)
    left = pad // 2
    right = pad - left
    return f"*{' ' * left}{text}{' ' * right}*"


def indent_box(text: str | List[str]) -> List[str]:
    """LISP indent-box: lines wrapped in a star border, each line in '* ... *' form."""
    out = [_border_line()]
    if isinstance(text, str):
        out.append(_box_line(" " + text))
    else:
        for line in text:
            out.append(_box_line(" " + line))
    out.append(_border_line())
    return out


def center_box(text: str) -> List[str]:
    """LISP center-box: title centered between two star borders."""
    return [_border_line(), _centered_box_line(text), _border_line()]


# ---------------------------------------------------------------------------
# Stance pretty-printing (mirrors `#{Stance (N) [IMP:SIDE] ISSUE (SOURCE_DB:SOURCE)}`)
# ---------------------------------------------------------------------------

def _stance_index(stance: Sequence[Any], counter: List[int]) -> int:
    counter[0] += 1
    return counter[0]


def _format_stance(stance: Sequence[Any], idx: int) -> str:
    if not isinstance(stance, (list, tuple)) or len(stance) < 2:
        return f"#{{Stance ({idx}) {stance}}}"
    issue = str(stance[0]).upper() if len(stance) > 0 else "?"
    side = str(stance[1]).upper() if len(stance) > 1 else "?"
    side = {"FOR": "PRO", "AGN": "CON"}.get(side, side)
    importance = str(stance[2]).upper() if len(stance) > 2 else "D"
    source = str(stance[3]).upper() if len(stance) > 3 else "?"
    source_db = str(stance[4]).upper() if len(stance) > 4 else "?"
    return f"#{{Stance ({idx}) [{importance}:{side}] {issue} ({source_db}:{source})}}"


def _format_stance_list(stances: Sequence[Any], counter: List[int], indent: int = 1) -> str:
    """Format a list of stances with surrounding parens, mirror LISP my-pretty-print."""
    if not stances:
        return "NIL"
    parts: List[str] = []
    for i, st in enumerate(stances):
        idx = _stance_index(st, counter)
        parts.append(_format_stance(st, idx))
    if len(parts) == 1:
        return f"({parts[0]})"
    pad = " " * indent
    body = parts[0]
    for tail in parts[1:]:
        body += "\n" + pad + tail
    return f"({body})"


def _format_nested_reason(reason: Any, counter: List[int], indent: int) -> str:
    """Render Reason / Downside which is a list-of-clusters-of-stances (LISP group-reasons)."""
    if not reason:
        return "NIL"
    if isinstance(reason, list) and reason and isinstance(reason[0], list):
        first = reason[0]
        if first and isinstance(first[0], list):
            # Nested: list of clusters
            cluster_strs = []
            for cluster in reason:
                cluster_strs.append(_format_stance_list(cluster, counter, indent + 1))
            pad = " " * indent
            joined = ("\n" + pad).join(cluster_strs)
            return f"({joined})"
        # Flat list of stances
        return _format_stance_list(reason, counter, indent)
    return str(reason)


# ---------------------------------------------------------------------------
# Verbose trace
# ---------------------------------------------------------------------------

def _bill_remarks(bill: Any) -> List[str]:
    remarks = getattr(bill, "remarks", []) or []
    if isinstance(remarks, str):
        return [remarks]
    return [str(r) for r in remarks]


def _strategy_lines(strategy: Any) -> List[str]:
    if not strategy:
        return ["Strategy:", "Name:          (none)"]
    out = ["Strategy:"]
    for label, attr in (
        ("Name:", "name"),
        ("Synonyms:", "synonyms_list"),
        ("Rank:", "rank"),
        ("Test-Code:", "test_code"),
        ("Preamble:", "preamble"),
        ("Protocol:", "protocol"),
        ("Symbol:", "symbol"),
    ):
        val = getattr(strategy, attr, None)
        if val is None or (isinstance(val, (list, tuple)) and not val):
            continue
        if isinstance(val, (list, tuple)):
            val = "(" + " ".join(str(v) for v in val) + ")"
        out.append(f"{label:<15}{val}")
    return out


def _bill_lines(bill: Any) -> List[str]:
    out = ["Bill:"]
    for label, attr in (
        ("Name:", "name"),
        ("English:", "english"),
        ("Bnumber:", "bnumber"),
        ("Importance:", "importance"),
        ("Issues:", "issues"),
        ("Symbol:", "symbol"),
    ):
        val = getattr(bill, attr, None)
        if val is None or val == "":
            continue
        if isinstance(val, (list, tuple)):
            val = "(" + " ".join(str(v) for v in val) + ")"
        out.append(f"{label:<15}{val}")
    remarks = _bill_remarks(bill)
    if remarks:
        out.append(f"{'Remarks:':<15}")
        out.extend(remarks)
    return out


def _member_lines(member: Any) -> List[str]:
    out = ["Member:"]
    for label, attr in (
        ("Name:", "name"),
        ("Fname:", "fname"),
        ("Lname:", "lname"),
        ("Party:", "party"),
        ("District:", "district"),
        ("Term-Start:", "term_start"),
        ("Term-End:", "term_end"),
        ("Symbol:", "symbol"),
    ):
        val = getattr(member, attr, None)
        if val is None or val == "":
            continue
        out.append(f"{label:<15}{val}")
    return out


def render_verbose_trace(decision: Any, member: Any, bill: Any) -> str:
    """Mirror LISP runtime trace: header + analysis + strategies + decision + rationale."""
    counter = [0]
    lines: List[str] = []

    decision_id = getattr(decision, "index", None)
    if decision_id is None:
        decision_id = getattr(decision, "symbol", None) or "?"
    else:
        decision_id = str(decision_id)

    # Header --------------------------------------------------------------
    header_lines = [
        f"Decision: {' ' * 6}@{decision_id}",
        f"Member: {' ' * 8}{getattr(member, 'name', '')}",
        f"Bill: {' ' * 10}{getattr(bill, 'name', '')}",
    ]
    header_lines.extend(_bill_remarks(bill))
    lines.extend(indent_box(header_lines))

    # Analyzing alternative positions ------------------------------------
    lines.append("")
    lines.extend(center_box("Analyzing alternative positions"))

    bnum = getattr(bill, "bnumber", "")

    for_stances = getattr(decision, "for_stances", []) or []
    agn_stances = getattr(decision, "agn_stances", []) or []

    lines.append("")
    lines.extend(indent_box(f"Vote FOR {bnum}"))
    lines.append("")
    lines.append(f"Considering implications of vote FOR {bnum}")
    lines.append(_format_stance_list(for_stances, counter))

    lines.extend(indent_box(f"Vote AGN {bnum}"))
    lines.append("")
    lines.append(f"Considering implications of vote AGN {bnum}")
    lines.append(_format_stance_list(agn_stances, counter))

    # Applying decision strategies ---------------------------------------
    lines.extend(center_box("Applying decision strategies"))

    # If the decision triggered deeper analysis, mirror the re-analysis box
    if getattr(decision, "deeper_analysis", False):
        lines.append("")
        lines.extend(center_box("Re-Analyzing alternative positions"))

    # Decision detail box -------------------------------------------------
    lines.append("")
    lines.extend(center_box(f"Decision @{decision_id}"))
    lines.append("")
    lines.extend(_bill_lines(bill))
    lines.append("")
    lines.extend(_member_lines(member))
    lines.append("")
    strategy = getattr(decision, "strategy", None)
    lines.extend(_strategy_lines(strategy))
    lines.append("")
    result = getattr(decision, "result", None) or "NIL"
    lines.append(f"Result:        {result}")
    reason = getattr(decision, "reason", []) or []
    if reason:
        rendered = _format_nested_reason(reason, counter, indent=15)
        lines.append(f"Reason:        {rendered}")
    downside = getattr(decision, "downside", []) or []
    if downside:
        rendered = _format_nested_reason(downside, counter, indent=15)
        lines.append(f"Downside:      {rendered}")
    deeper = getattr(decision, "deeper_analysis", None)
    if deeper:
        lines.append(f"Deeper-Analysis: {deeper}")
    lines.append("Status:        Active")

    # English rationale --------------------------------------------------
    lines.append("")
    lines.extend(indent_box("English rationale:"))
    explanation = getattr(decision, "explanation", "") or ""
    if explanation.startswith("English rationale:"):
        # _generate_explanation injects the same header; strip it.
        explanation = explanation.split("\n", 1)[1] if "\n" in explanation else ""
    if explanation:
        lines.append(explanation.rstrip())

    # Trailer ------------------------------------------------------------
    lines.append("")
    lines.extend(center_box(f"End of Decision @{decision_id}"))

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Basic output
# ---------------------------------------------------------------------------

def render_basic(decision: Any, member: Any, bill: Any) -> str:
    strategy = getattr(decision, "strategy", None)
    strat_name = getattr(strategy, "name", "(no decision)") if strategy else "(no decision)"
    result = getattr(decision, "result", None) or "NIL"
    explanation = getattr(decision, "explanation", "") or ""
    if explanation.startswith("English rationale:"):
        explanation = explanation.split("\n", 1)[1] if "\n" in explanation else ""
    out = [
        f"Member:   {getattr(member, 'name', '')}  ({getattr(member, 'symbol', '')})",
        f"Bill:     {getattr(bill, 'name', '')}  [{getattr(bill, 'bnumber', '')}]",
        f"Result:   {result}",
        f"Strategy: {strat_name}",
    ]
    if explanation.strip():
        out.append("")
        out.append(explanation.strip())
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the VOTE simulator for a single member/bill pair and emit either "
            "the LISP-equivalent verbose trace (default) or basic results."
        ),
    )
    parser.add_argument("member", help="Member symbol, name, or last-name (e.g. UDALL, MEMBER.1025).")
    parser.add_argument("bill", help="Bill symbol, name, or bnumber (e.g. HR-2978, BILL.155).")
    parser.add_argument(
        "--basic",
        action="store_true",
        help="Emit only basic results (member, bill, result, strategy, rationale).",
    )
    parser.add_argument(
        "--deterministic",
        action="store_true",
        help="Always pick the first phrasing alternative (stable English output).",
    )
    parser.add_argument(
        "--audience",
        default=None,
        help="Optional group symbol/name to bias the explanation audience.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Write the rendered output to this path instead of stdout.",
    )
    parser.add_argument(
        "--quiet-init",
        action="store_true",
        help="Suppress the database initialization banner emitted on startup.",
    )
    args = parser.parse_args(argv)

    if args.deterministic:
        set_pick_mode("first")

    if args.quiet_init:
        import io
        import contextlib

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            manager = initialize_system()
    else:
        manager = initialize_system()

    member, bill = resolve(manager, args.member, args.bill)

    simulator = VOTESimulator(manager)
    decision = simulator.vote(
        getattr(member, "symbol"),
        getattr(bill, "symbol"),
        verbose=False,
        audience=args.audience,
    )
    if decision is None:
        print(f"Error: simulator returned no decision for {member.symbol} / {bill.symbol}", file=sys.stderr)
        return 1

    if args.basic:
        rendered = render_basic(decision, member, bill)
    else:
        rendered = render_verbose_trace(decision, member, bill)

    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        # The simulator prints "." to stdout; insert a newline so output starts cleanly.
        print()
        print(rendered, end="")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
