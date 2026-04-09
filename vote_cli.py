from __future__ import annotations

import argparse
import difflib
import re

from typing import Any

from db.data_loaders import initialize_system
from db.repl import VOTERepl
from pol.cg import VOTESimulator
from pol.strats import run_test


def _attr(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _normalize(text: Any) -> str:
    return str(text or "").strip().upper()


def _compact(text: Any) -> str:
    return re.sub(r"[^A-Z0-9]", "", _normalize(text))


def _find_member_symbol(manager: Any, raw_member: str) -> str | None:
    members_db = manager.databases.get("MEMBERS")
    if not members_db:
        return None

    target = _normalize(raw_member)
    target_compact = _compact(raw_member)
    if not target:
        return None

    exact_map: dict[str, str] = {}
    compact_map: dict[str, str] = {}
    token_map: dict[str, set[str]] = {}

    def add_token(token: str, symbol: str) -> None:
        token = _normalize(token)
        if not token:
            return
        token_map.setdefault(token, set()).add(symbol)

    for member in members_db.all_items:
        symbol = _attr(member, "symbol")
        name = _attr(member, "name")
        lname = _attr(member, "lname")
        fname = _attr(member, "fname")
        if symbol:
            exact_map[_normalize(symbol)] = symbol
            compact_map[_compact(symbol)] = symbol
            add_token(symbol, symbol)
        if name:
            exact_map[_normalize(name)] = symbol
            compact_map[_compact(name)] = symbol
            for token in re.findall(r"[A-Za-z0-9]+", str(name)):
                add_token(token, symbol)
        if lname:
            add_token(lname, symbol)
            compact_map[_compact(lname)] = symbol
        if fname:
            add_token(fname, symbol)
            compact_map[_compact(fname)] = symbol

    if target in exact_map:
        return exact_map[target]

    if target_compact in compact_map:
        return compact_map[target_compact]

    if target in token_map:
        matches = sorted(token_map[target])
        if len(matches) == 1:
            return matches[0]
        print(f"Ambiguous member token '{raw_member}'. Matches: {', '.join(matches[:10])}")
        return None

    candidates = list(exact_map.keys())
    close = difflib.get_close_matches(target, candidates, n=1, cutoff=0.6)
    if close:
        return exact_map[close[0]]

    return None


def _find_bill_symbol(manager: Any, raw_bill: str) -> str | None:
    bills_db = manager.databases.get("BILLS")
    if not bills_db:
        return None

    target = _normalize(raw_bill)
    target_compact = _compact(raw_bill)
    if not target:
        return None

    exact_map: dict[str, str] = {}
    compact_map: dict[str, str] = {}
    token_map: dict[str, set[str]] = {}

    def add_token(token: str, symbol: str) -> None:
        token = _normalize(token)
        if not token:
            return
        token_map.setdefault(token, set()).add(symbol)

    for bill in bills_db.all_items:
        symbol = _attr(bill, "symbol")
        name = _attr(bill, "name")
        bnumber = _attr(bill, "bnumber")
        synonyms = _attr(bill, "synonyms_list", _attr(bill, "synonyms", [])) or []

        if symbol:
            exact_map[_normalize(symbol)] = symbol
            compact_map[_compact(symbol)] = symbol
        if name:
            exact_map[_normalize(name)] = symbol
            compact_map[_compact(name)] = symbol
            for token in re.findall(r"[A-Za-z0-9]+", str(name)):
                add_token(token, symbol)
        if bnumber:
            exact_map[_normalize(bnumber)] = symbol
            compact_map[_compact(bnumber)] = symbol
            add_token(bnumber, symbol)
        for synonym in synonyms:
            exact_map[_normalize(synonym)] = symbol
            compact_map[_compact(synonym)] = symbol
            add_token(synonym, symbol)

    if target in exact_map:
        return exact_map[target]

    if target_compact in compact_map:
        return compact_map[target_compact]

    if target in token_map:
        matches = sorted(token_map[target])
        if len(matches) == 1:
            return matches[0]
        print(f"Ambiguous bill token '{raw_bill}'. Matches: {', '.join(matches[:10])}")
        return None

    candidates = list(exact_map.keys())
    close = difflib.get_close_matches(target, candidates, n=1, cutoff=0.6)
    if close:
        return exact_map[close[0]]

    return None


def _diagnose_vote(manager: Any, simulator: VOTESimulator, member_symbol: str, bill_symbol: str) -> None:
    members_db = manager.databases.get("MEMBERS")
    bills_db = manager.databases.get("BILLS")
    strats_db = manager.databases.get("STRATEGIES")

    member = next((m for m in (members_db.all_items if members_db else []) if _attr(m, "symbol") == member_symbol), None)
    bill = next((b for b in (bills_db.all_items if bills_db else []) if _attr(b, "symbol") == bill_symbol), None)

    print("\n--- Diagnostic Report ---")
    if not member or not bill:
        print("Unable to build diagnostic context (member or bill not found).")
        return

    print(f"Member: {member_symbol} | {_attr(member, 'name')}")
    print(f"Bill:   {bill_symbol} | {_attr(bill, 'bnumber')} | {_attr(bill, 'name')}")

    member_stances = _attr(member, "stances", []) or []
    member_credo = _attr(member, "credo", []) or []
    member_rel = _attr(member, "relations", []) or []
    member_pro_rel = _attr(member, "pro_rel_stances", []) or []
    member_votes = _attr(member, "votes", []) or []

    print("Input signal availability:")
    print(f"  member.stances:         {len(member_stances)}")
    print(f"  member.credo:           {len(member_credo)}")
    print(f"  member.relations:       {len(member_rel)}")
    print(f"  member.pro_rel_stances: {len(member_pro_rel)}")
    print(f"  member.votes:           {len(member_votes)}")

    bill_for = _attr(bill, "stance_for", []) or []
    bill_agn = _attr(bill, "stance_agn", []) or []
    print(f"  bill.stance_for:        {len(bill_for)}")
    print(f"  bill.stance_agn:        {len(bill_agn)}")

    decision = simulator.vote(member_symbol, bill_symbol, verbose=False)
    if not decision:
        print("Simulator returned no decision object.")
        return

    print("Derived stance match results:")
    print(f"  decision.for_stances:   {len(_attr(decision, 'for_stances', []) or [])}")
    print(f"  decision.agn_stances:   {len(_attr(decision, 'agn_stances', []) or [])}")

    if not strats_db or not strats_db.all_items:
        print("No strategies available.")
        return

    ordered_strategies = (
        simulator._order_strategies_lisp(strats_db.all_items)
        if hasattr(simulator, '_order_strategies_lisp')
        else list(strats_db.all_items)
    )

    print("Strategy test outcomes (run_test):")
    for strategy in ordered_strategies:
        name = _attr(strategy, "name", "<unnamed>")
        code = _attr(strategy, "test_code")
        try:
            matched = bool(run_test(code, decision, strategy))
        except Exception as exc:
            print(f"  - {name}: ERROR ({exc})")
            continue
        print(f"  - {name}: {'PASS' if matched else 'FAIL'}")

    final_strategy = _attr(_attr(decision, "strategy"), "name")
    final_result = _attr(decision, "result")
    print(f"Final selected strategy: {final_strategy}")
    print(f"Final vote result:       {final_result}")
    print("-------------------------")


def run_vote(
    member: str,
    bill: str,
    data_dir: str | None = None,
    verbose: bool = True,
    diagnose: bool = False,
) -> int:
    manager = initialize_system(data_directory=data_dir)
    manager.simulator = VOTESimulator(manager)

    member_symbol = _find_member_symbol(manager, member)
    if not member_symbol:
        print(f"Could not resolve member '{member}'.")
        return 2

    bill_symbol = _find_bill_symbol(manager, bill)
    if not bill_symbol:
        print(f"Could not resolve bill '{bill}'.")
        return 2

    try:
        decision = manager.simulator.vote(member_symbol, bill_symbol, verbose=verbose)
    except Exception as exc:
        print("Vote simulation failed.")
        print(f"Reason: {exc}")
        return 1

    if diagnose:
        _diagnose_vote(manager, manager.simulator, member_symbol, bill_symbol)
    if decision is None:
        print("Vote simulation did not produce a decision.")
        return 1

    strategy_name = _attr(_attr(decision, "strategy"), "name")
    result = _attr(decision, "result")
    print("\n--- Vote Result ---")
    print(f"Member:   {member_symbol}")
    print(f"Bill:     {bill_symbol}")
    print(f"Result:   {result}")
    print(f"Strategy: {strategy_name}")
    return 0


def run_db_shell(data_dir: str | None = None, start_db: str | None = None) -> int:
    manager = initialize_system(data_directory=data_dir)

    if start_db:
        manager.change_db_command(start_db)

    available = ", ".join(sorted(manager.databases.keys()))
    print(f"Available DBs: {available}")
    print("Use: dbase <DBNAME> to switch context (example: dbase MEMBERS)\n")

    shell = VOTERepl(manager)
    shell.start()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="VOTE Python command-line tools")
    subparsers = parser.add_subparsers(dest="command")

    db_shell = subparsers.add_parser("db-shell", help="Launch interactive VOTE DB shell")
    db_shell.add_argument(
        "--data-dir",
        default=None,
        help="Optional path to data directory containing JSON files",
    )
    db_shell.add_argument(
        "--start-db",
        default="BILLS",
        help="Initial DB context (default: BILLS)",
    )

    vote_cmd = subparsers.add_parser("vote", help="Simulate one vote decision")
    vote_cmd.add_argument("--member", required=True, help="Member symbol or name")
    vote_cmd.add_argument("--bill", required=True, help="Bill symbol, bnumber, or name")
    vote_cmd.add_argument(
        "--data-dir",
        default=None,
        help="Optional path to data directory containing JSON files",
    )
    vote_cmd.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress detailed simulation trace output",
    )
    vote_cmd.add_argument(
        "--diagnose",
        action="store_true",
        help="Print detailed diagnostics for stance matching and strategy tests",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "db-shell":
        return run_db_shell(data_dir=args.data_dir, start_db=args.start_db)

    if args.command == "vote":
        return run_vote(
            member=args.member,
            bill=args.bill,
            data_dir=args.data_dir,
            verbose=not args.quiet,
            diagnose=args.diagnose,
        )

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
