# Translated Legacy Lisp Tests

This directory contains Python translations of the portable logic snippets from `lisp/test`.

## Included

- `test_e_and_fact.py` from `lisp/test/e.lisp` and `lisp/test/fact.lisp`
- `test_symbol_plus.py` from `lisp/test/symbol-plus.lisp`
- `test_romans.py` from `lisp/test/romans.lisp`

## Deferred on purpose

The remaining files under `lisp/test` are mostly one-off experiments, editor/UI demos, or MCL/CCL-specific artifacts that are not part of the current Python runtime:

- MCL dialog/menu samples: `dialog.lisp`, `edit-box.lisp`, `hello-dialog-2.lisp`, `hello-dialog-3.lisp`, `MyMenu.lisp`
- Lisp implementation experiments: `argument-precedence.lisp`, `cl-eval.cl`, `cl-eval2.cl`, `chap scope.cl`, `shared.lisp`, `take-a-break.lisp`, `Temp.lisp`

These can be translated later if you want a historical parity package, but they are not required for VOTE-Python functionality.
