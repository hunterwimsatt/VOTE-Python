from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from pathlib import Path

from db.data_loaders import initialize_system
from pol.cg import VOTESimulator


def _norm(value) -> str:
    text = str(value or "").strip().upper()
    return text if text else "NIL"


def _build_bill_index(bills):
    index = {}
    for bill in bills:
        symbol = str(getattr(bill, "symbol", "") or "").upper()
        name = str(getattr(bill, "name", "") or "").upper()
        bnumber = str(getattr(bill, "bnumber", "") or "").upper()
        synonyms = [str(x).upper() for x in (getattr(bill, "synonyms_list", []) or [])]

        for key in {symbol, name, bnumber, *synonyms}:
            if key:
                index[key] = bill
    return index


def collect_pairs(manager, count: int):
    members = manager.databases["MEMBERS"].all_items
    bills = manager.databases["BILLS"].all_items
    bill_index = _build_bill_index(bills)

    pairs = []
    seen = set()
    for member in members:
        votes = getattr(member, "votes", []) or []
        for vote in votes:
            if not isinstance(vote, (list, tuple)) or len(vote) < 2:
                continue
            vote_bill = str(vote[0]).upper()
            bill = bill_index.get(vote_bill)
            if not bill:
                continue
            pair = (str(getattr(member, "symbol")), str(getattr(bill, "symbol")))
            if pair in seen:
                continue
            seen.add(pair)
            pairs.append(pair)
            break
        if len(pairs) >= count:
            break

    return pairs


def collect_all_pairs(manager):
    members = manager.databases["MEMBERS"].all_items
    bills = manager.databases["BILLS"].all_items
    bill_index = _build_bill_index(bills)

    pairs = []
    seen = set()
    for member in members:
        votes = getattr(member, "votes", []) or []
        member_symbol = str(getattr(member, "symbol"))
        for vote in votes:
            if not isinstance(vote, (list, tuple)) or len(vote) < 2:
                continue
            vote_bill = str(vote[0]).upper()
            bill = bill_index.get(vote_bill)
            if not bill:
                continue
            pair = (member_symbol, str(getattr(bill, "symbol")))
            if pair in seen:
                continue
            seen.add(pair)
            pairs.append(pair)

    return pairs


def run_python_results(manager, pairs):
    simulator = VOTESimulator(manager)
    results = {}
    for member_symbol, bill_symbol in pairs:
        decision = simulator.vote(member_symbol, bill_symbol, verbose=False)
        result = _norm(getattr(decision, "result", None)) if decision else "ERROR"
        strategy = _norm(getattr(getattr(decision, "strategy", None), "name", None)) if decision else "ERROR"
        results[(member_symbol, bill_symbol)] = (result, strategy)
    return results


def _build_lisp_script(pairs, loader_path: Path):
    pair_rows = "\n".join([f'    ("{m}" "{b}")' for m, b in pairs])
    return f'''(load "lisp/sbclrc.lisp")
(load "{loader_path.as_posix()}")
(init-pol)
(no-output t)
(dolist (pair '(
{pair_rows}
  ))
  (destructuring-bind (m b) pair
    (handler-case
        (let* ((dec (vote (read-from-string m) (read-from-string b)))
               (res (decision-result dec))
               (strat (decision-strategy dec))
               (sname (if strat (strategy-name strat) nil)))
                    (format t "~%PARITY|~A|~A|~A|~A~%" m b res sname))
      (error (e)
                (format t "~%PARITY|~A|~A|ERROR|~A~%" m b e)))))
(quit)
'''


def _create_patched_loader(repo_root: Path) -> Path:
    original_loader = repo_root / "lisp" / "load_vote.lisp"
    loader_text = original_loader.read_text(encoding="utf-8")

    vote_root = f'{(repo_root / "lisp").as_posix()}/'
    loader_text = loader_text.replace('/c/cs458/lisp/', vote_root)
    loader_text = loader_text.replace(
        '(load (merge-pathnames (format nil "myload.~A" *compiled-extension*) vote-root))',
        '(load (merge-pathnames "myload.lisp" vote-root))',
    )

    with tempfile.NamedTemporaryFile("w", suffix=".lisp", delete=False, encoding="utf-8") as temp_loader:
        temp_loader.write(loader_text)
        return Path(temp_loader.name)


def run_lisp_results(sbcl_exe: str, repo_root: Path, pairs):
    loader_path = _create_patched_loader(repo_root)
    script_text = _build_lisp_script(pairs, loader_path)
    with tempfile.NamedTemporaryFile("w", suffix=".lisp", delete=False, encoding="utf-8") as temp_script:
        temp_script.write(script_text)
        script_path = Path(temp_script.name)

    cmd = [sbcl_exe, "--noinform", "--disable-debugger", "--script", str(script_path)]
    proc = subprocess.run(
        cmd,
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        timeout=600,
    )

    results = {}
    for line in proc.stdout.splitlines():
        marker_index = line.find("PARITY|")
        if marker_index < 0:
            continue
        parity_line = line[marker_index:]
        parts = parity_line.split("|", 4)
        if len(parts) < 5:
            continue
        _, member_symbol, bill_symbol, result, strategy = parts
        results[(member_symbol, bill_symbol)] = (_norm(result), _norm(strategy))

    return results, proc.returncode, proc.stdout, proc.stderr


def run_lisp_results_chunked(sbcl_exe: str, repo_root: Path, pairs, chunk_size: int):
    all_results = {}
    combined_stdout = []
    combined_stderr = []
    exit_codes = []

    if chunk_size <= 0:
        chunk_size = len(pairs) or 1

    total_chunks = (len(pairs) + chunk_size - 1) // chunk_size
    for chunk_index in range(total_chunks):
        start = chunk_index * chunk_size
        end = min(start + chunk_size, len(pairs))
        chunk = pairs[start:end]

        print(f"Running Lisp chunk {chunk_index + 1}/{total_chunks} ({len(chunk)} pairs)...")
        chunk_results, rc, stdout, stderr = run_lisp_results(sbcl_exe, repo_root, chunk)
        all_results.update(chunk_results)
        exit_codes.append(rc)
        if stdout:
            combined_stdout.append(stdout)
        if stderr:
            combined_stderr.append(stderr)

    final_rc = 0 if all(code == 0 for code in exit_codes) else 1
    return all_results, final_rc, "\n".join(combined_stdout), "\n".join(combined_stderr)


def compare_results(py_results, lisp_results, pairs):
    rows = []
    for pair in pairs:
        py = py_results.get(pair, ("MISSING", "MISSING"))
        li = lisp_results.get(pair, ("MISSING", "MISSING"))
        match_result = py[0] == li[0]
        match_strategy = py[1] == li[1]
        rows.append((pair[0], pair[1], py[0], li[0], py[1], li[1], match_result, match_strategy))
    return rows


def main():
    parser = argparse.ArgumentParser(description="Compare Python vs Lisp vote outputs on sampled pairs")
    parser.add_argument("--sbcl", required=True, help="Full path to sbcl.exe")
    parser.add_argument("--count", type=int, default=20, help="Number of pairs to sample")
    parser.add_argument("--exhaustive", action="store_true", help="Compare all unique member/bill pairs present in member vote histories")
    parser.add_argument("--chunk-size", type=int, default=200, help="Pairs per SBCL run in exhaustive mode")
    parser.add_argument("--max-diffs", type=int, default=200, help="Maximum number of diff rows to print")
    parser.add_argument("--csv", help="Optional path to write full comparison rows as CSV")
    parser.add_argument("--exclude-lisp-errors", action="store_true", help="Exclude Lisp ERROR rows from headline metrics and diff listing")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent
    manager = initialize_system()
    if args.exhaustive:
        pairs = collect_all_pairs(manager)
        print("Mode: exhaustive")
    else:
        pairs = collect_pairs(manager, count=args.count)
        print("Mode: sampled")

    print(f"Pairs: {len(pairs)}")
    py_results = run_python_results(manager, pairs)

    if args.exhaustive and len(pairs) > args.chunk_size:
        lisp_results, rc, stdout, stderr = run_lisp_results_chunked(args.sbcl, repo_root, pairs, args.chunk_size)
    else:
        lisp_results, rc, stdout, stderr = run_lisp_results(args.sbcl, repo_root, pairs)
    print(f"SBCL exit code: {rc}")
    if rc != 0:
        print("SBCL stderr (truncated):")
        print("\n".join(stderr.splitlines()[:30]))

    rows = compare_results(py_results, lisp_results, pairs)

    lisp_error_rows = [r for r in rows if r[3] == "ERROR"]
    comparable_rows = [r for r in rows if r[3] != "ERROR"]
    display_rows = comparable_rows if args.exclude_lisp_errors else rows

    exact_result_matches = sum(1 for r in display_rows if r[6])
    exact_strategy_matches = sum(1 for r in display_rows if r[7])
    comparable_result_matches = sum(1 for r in comparable_rows if r[6])
    comparable_strategy_matches = sum(1 for r in comparable_rows if r[7])

    result_only = 0
    strategy_only = 0
    both_diff = 0
    for _, _, _, _, _, _, ok_res, ok_strat in comparable_rows:
        if not ok_res and ok_strat:
            result_only += 1
        elif ok_res and not ok_strat:
            strategy_only += 1
        elif not ok_res and not ok_strat:
            both_diff += 1

    mismatched_bills = {}
    for _, bill_symbol, _, _, _, _, ok_res, ok_strat in rows:
        if ok_res and ok_strat:
            continue
        mismatched_bills[bill_symbol] = mismatched_bills.get(bill_symbol, 0) + 1
    top_bills = sorted(mismatched_bills.items(), key=lambda item: item[1], reverse=True)[:10]

    scope_label = "(Lisp errors excluded)" if args.exclude_lisp_errors else ""
    print(f"Result matches:   {exact_result_matches}/{len(display_rows)} {scope_label}".rstrip())
    print(f"Strategy matches: {exact_strategy_matches}/{len(display_rows)} {scope_label}".rstrip())
    print(f"Lisp runtime errors: {len(lisp_error_rows)}")
    if comparable_rows:
        print(f"Comparable (excluding Lisp errors): {len(comparable_rows)}")
        print(f"Comparable result matches:   {comparable_result_matches}/{len(comparable_rows)}")
        print(f"Comparable strategy matches: {comparable_strategy_matches}/{len(comparable_rows)}")
        print(f"Mismatch breakdown (comparable): result-only={result_only}, strategy-only={strategy_only}, both={both_diff}")

    if top_bills:
        print("Top mismatched bills:")
        for bill_symbol, count in top_bills:
            print(f"  - {bill_symbol}: {count}")

    if args.csv:
        csv_path = Path(args.csv)
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "member_symbol",
                "bill_symbol",
                "python_result",
                "lisp_result",
                "python_strategy",
                "lisp_strategy",
                "result_match",
                "strategy_match",
                "lisp_error",
            ])
            for member_symbol, bill_symbol, py_res, li_res, py_strat, li_strat, ok_res, ok_strat in rows:
                writer.writerow([
                    member_symbol,
                    bill_symbol,
                    py_res,
                    li_res,
                    py_strat,
                    li_strat,
                    ok_res,
                    ok_strat,
                    li_res == "ERROR",
                ])
        print(f"CSV written: {csv_path}")

    print("\nDifferences:")
    diff_count = 0
    printed_diffs = 0
    for member_symbol, bill_symbol, py_res, li_res, py_strat, li_strat, ok_res, ok_strat in display_rows:
        if ok_res and ok_strat:
            continue
        diff_count += 1
        if printed_diffs < args.max_diffs:
            printed_diffs += 1
            print(f"- {member_symbol} vs {bill_symbol}: result PY={py_res} Lisp={li_res}; strategy PY={py_strat} Lisp={li_strat}")

    if diff_count == 0:
        print("None. All sampled pairs matched.")
    elif diff_count > printed_diffs:
        print(f"... {diff_count - printed_diffs} more differences not shown (use --max-diffs to increase).")


if __name__ == "__main__":
    main()
