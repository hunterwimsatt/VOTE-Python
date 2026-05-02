from pathlib import Path
import re
import subprocess
from compare_explanations import resolve_member_bill, run_lisp_explanation
from db.data_loaders import initialize_system
from pol.cg import VOTESimulator

SBCL = r"C:\Program Files\Steel Bank Common Lisp\sbcl.exe"

def parse_mismatches(out_file: Path):
    text = out_file.read_text(encoding='utf-16', errors='ignore')
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith('- MEMBER.')]
    pairs = []
    for ln in lines:
        m = re.search(r"- (MEMBER\.\d+) vs (BILL\.\d+):", ln)
        if m:
            pairs.append((m.group(1), m.group(2)))
    return list(dict.fromkeys(pairs))

def main():
    repo = Path(__file__).resolve().parent
    cand = Path('output2.txt')
    if not cand.exists():
        cand = Path('output_trial.txt') if Path('output_trial.txt').exists() else Path('output_corrected.txt')
    pairs = parse_mismatches(cand)
    print(f"Found {len(pairs)} mismatches; limiting to first 200")
    pairs = pairs[:200]

    manager = initialize_system()
    sim = VOTESimulator(manager)

    out = Path('explanations_comparison.txt')
    with out.open('w', encoding='utf-8') as f:
        for member_sym, bill_sym in pairs:
            try:
                member, bill = resolve_member_bill(manager, member_sym, bill_sym)
            except Exception as e:
                f.write(f"PAIR: {member_sym} vs {bill_sym} - RESOLVE ERROR: {e}\n\n")
                continue

            dec = sim.vote(member_sym, bill_sym, verbose=False)
            py_expl = getattr(dec, 'explanation', None) or ''

            try:
                lisp_expl = run_lisp_explanation(SBCL, repo, member_sym, bill_sym, deterministic=True)
            except Exception as e:
                lisp_expl = f"LISP ERROR: {e}"

            f.write(f"PAIR: {member_sym} vs {bill_sym}\n")
            f.write("--- PYTHON EXPLANATION ---\n")
            f.write(py_expl + "\n")
            f.write("--- LISP EXPLANATION ---\n")
            f.write(lisp_expl + "\n\n")

    print(f"Wrote {out}")

if __name__ == '__main__':
    main()
