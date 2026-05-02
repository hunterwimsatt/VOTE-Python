"""Quick-and-dirty diff between vote.py verbose output and the LISP runvote.script.

Used to validate that the Python recreation produces a structurally compatible
trace.  Compares the section markers, headings, and overall length.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def main() -> int:
    script_path = Path("lisp/runvote.script")
    py_path = Path("output_verbose.txt")
    if not script_path.exists() or not py_path.exists():
        print("Missing input files", file=sys.stderr)
        return 1

    py = py_path.read_text(encoding="utf-8", errors="replace")
    raw = script_path.read_text(encoding="utf-8", errors="replace")

    start = raw.find("* (vote 'udall 'hr-2978)")
    end = raw.find("#{Decision (23)", start)
    lisp = raw[start:end] if start != -1 and end != -1 else raw

    print(f"PYTHON LINES : {len(py.splitlines())}")
    print(f"LISP LINES   : {len(lisp.splitlines())}")
    print()
    sections = [
        "Analyzing alternative positions",
        "Vote FOR HR-2978",
        "Vote AGN HR-2978",
        "Applying decision strategies",
        "English rationale",
        "End of Decision",
    ]
    width = max(len(s) for s in sections)
    print("Section markers:")
    for s in sections:
        print(f"  {s.ljust(width)}  PY={s in py!s:<5} LISP={s in lisp!s}")

    print()
    print("Python output (first 40 lines):")
    for line in py.splitlines()[:40]:
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
