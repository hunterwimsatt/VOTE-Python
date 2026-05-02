"""Summarise the parity_report.csv produced by compare_lisp_python.py."""
from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path


def main() -> int:
    path = Path("parity_report.csv")
    if not path.exists():
        print("parity_report.csv not found - run compare_lisp_python.py --csv parity_report.csv first")
        return 1

    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    total = len(rows)

    lisp_errors = [r for r in rows if r["lisp_error"].lower() == "true"]
    comparable = [r for r in rows if r["lisp_error"].lower() != "true"]

    result_matches = sum(1 for r in comparable if r["result_match"] == "True")
    strategy_matches = sum(1 for r in comparable if r["strategy_match"] == "True")

    perfect = sum(1 for r in comparable if r["result_match"] == "True" and r["strategy_match"] == "True")
    result_only = sum(1 for r in comparable if r["result_match"] == "False" and r["strategy_match"] == "True")
    strategy_only = sum(1 for r in comparable if r["result_match"] == "True" and r["strategy_match"] == "False")
    both_diff = sum(1 for r in comparable if r["result_match"] == "False" and r["strategy_match"] == "False")

    print("=" * 64)
    print("VOTE Python <-> LISP exhaustive parity report")
    print("=" * 64)
    print(f"  Total pairs:              {total}")
    print(f"  LISP runtime errors:      {len(lisp_errors)}  (excluded from %s below)")
    print(f"  Comparable pairs:         {len(comparable)}")
    print()
    print("Headline parity (comparable rows only):")
    print(f"  Result matches:           {result_matches}/{len(comparable)} ({result_matches/len(comparable):.1%})")
    print(f"  Strategy matches:         {strategy_matches}/{len(comparable)} ({strategy_matches/len(comparable):.1%})")
    print(f"  Both match (full parity): {perfect}/{len(comparable)} ({perfect/len(comparable):.1%})")
    print()
    print("Mismatch breakdown:")
    print(f"  Result diff only:         {result_only}  (strategy agrees, vote differs)")
    print(f"  Strategy diff only:       {strategy_only}  (vote agrees, named strategy differs)")
    print(f"  Both differ:              {both_diff}")
    print()

    # Strategy substitution patterns
    pairs = Counter()
    for r in comparable:
        if r["strategy_match"] == "True":
            continue
        pairs[(r["python_strategy"], r["lisp_strategy"])] += 1

    print("Top strategy substitutions (PY -> LISP):")
    for (py_s, ls_s), n in pairs.most_common(15):
        print(f"  {n:4d}  Python={py_s:<22}  LISP={ls_s}")
    print()

    # Per-bill mismatch counts
    bill_mis = Counter()
    for r in comparable:
        if r["result_match"] == "True" and r["strategy_match"] == "True":
            continue
        bill_mis[r["bill_symbol"]] += 1

    print("Top bills with mismatches:")
    for bill, n in bill_mis.most_common(10):
        print(f"  {n:3d}  {bill}")

    # Lisp-error bills
    if lisp_errors:
        bill_err = Counter(r["bill_symbol"] for r in lisp_errors)
        print()
        print("Top bills triggering LISP runtime errors:")
        for bill, n in bill_err.most_common(5):
            print(f"  {n:3d}  {bill}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
