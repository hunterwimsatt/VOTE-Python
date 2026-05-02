from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from db.data_loaders import initialize_system
from gen.specials_gen import set_pick_mode
from pol.cg import VOTESimulator


def _norm(value: str) -> str:
    return str(value or "").strip().upper()


def _build_bill_index(bills):
    index = {}
    for bill in bills:
        symbol = _norm(getattr(bill, "symbol", ""))
        name = _norm(getattr(bill, "name", ""))
        bnumber = _norm(getattr(bill, "bnumber", ""))
        synonyms = [_norm(x) for x in (getattr(bill, "synonyms_list", []) or [])]
        for key in {symbol, name, bnumber, *synonyms}:
            if key:
                index[key] = bill
    return index


def _build_member_index(members):
    index = {}
    for member in members:
        symbol = _norm(getattr(member, "symbol", ""))
        name = _norm(getattr(member, "name", ""))
        if symbol:
            index[symbol] = member
        if name:
            index[name] = member
    return index


def resolve_member_bill(manager, member_key, bill_key):
    members = manager.databases["MEMBERS"].all_items
    bills = manager.databases["BILLS"].all_items
    member_index = _build_member_index(members)
    bill_index = _build_bill_index(bills)

    member = member_index.get(_norm(member_key))
    bill = bill_index.get(_norm(bill_key))
    if not member or not bill:
        raise ValueError("Could not resolve member or bill. Provide symbol, name, or bill number.")
    return member, bill


def _create_patched_loader(repo_root: Path) -> Path:
    original_loader = repo_root / "lisp" / "load_vote.lisp"
    loader_text = original_loader.read_text(encoding="utf-8")

    vote_root = f"{(repo_root / 'lisp').as_posix()}/"
    loader_text = loader_text.replace("/c/cs458/lisp/", vote_root)
    loader_text = loader_text.replace(
        "(load (merge-pathnames (format nil \"myload.~A\" *compiled-extension*) vote-root))",
        "(load (merge-pathnames \"myload.lisp\" vote-root))",
    )

    with tempfile.NamedTemporaryFile("w", suffix=".lisp", delete=False, encoding="utf-8") as temp_loader:
        temp_loader.write(loader_text)
        return Path(temp_loader.name)


def run_lisp_explanation(sbcl_exe: str, repo_root: Path, member_symbol: str, bill_symbol: str, deterministic: bool):
    loader_path = _create_patched_loader(repo_root)

    deterministic_block = ""
    if deterministic:
        deterministic_block = "(setf (symbol-function 'gen-pick-one) (lambda (&rest choices) (first choices)))"

        script_text = f"""\n
        (load "lisp/sbclrc.lisp")\n
        (load \"{loader_path.as_posix()}\")\n
        (init-pol)\n
        (no-output t)\n
        {deterministic_block}\n
        (let* ((dec (vote (read-from-string \"{member_symbol}\") (read-from-string \"{bill_symbol}\")))\n
                     (text (with-output-to-string (s) (english-rationale dec s))))\n
            (format t \"~%EXPLAIN-START~%~A~%EXPLAIN-END~%\" text)\n
        (quit)\n
        """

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

    output = proc.stdout
    start = output.find("EXPLAIN-START")
    end = output.find("EXPLAIN-END")
    if start == -1 or end == -1:
        raise RuntimeError(f"Failed to capture Lisp explanation.\nSTDERR:\n{proc.stderr}\nSTDOUT:\n{output}")
    explain = output[start + len("EXPLAIN-START"):end].strip()
    return explain


def main():
    parser = argparse.ArgumentParser(description="Compare Lisp vs Python explanation output for a vote")
    parser.add_argument("--sbcl", required=True, help="Full path to sbcl.exe")
    parser.add_argument("--member", required=True, help="Member symbol or name")
    parser.add_argument("--bill", required=True, help="Bill symbol, name, or bnumber")
    parser.add_argument("--audience", help="Optional audience group symbol")
    parser.add_argument("--deterministic", action="store_true", help="Force deterministic phrase selection")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent
    manager = initialize_system()

    member, bill = resolve_member_bill(manager, args.member, args.bill)
    member_symbol = getattr(member, "symbol")
    bill_symbol = getattr(bill, "symbol")

    if args.deterministic:
        set_pick_mode("first")

    simulator = VOTESimulator(manager)
    decision = simulator.vote(member_symbol, bill_symbol, verbose=False, audience=args.audience)
    py_explain = decision.explanation or ""

    lisp_explain = run_lisp_explanation(args.sbcl, repo_root, member_symbol, bill_symbol, args.deterministic)

    print("--- Python explanation ---")
    print(py_explain)
    print("\n--- Lisp explanation ---")
    print(lisp_explain)

    if py_explain.strip() == lisp_explain.strip():
        print("\nMATCH: explanations are identical")
    else:
        print("\nDIFF: explanations differ")


if __name__ == "__main__":
    main()
