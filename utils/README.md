# utils

Python translations of the portable pieces needed from `lisp/utils`.

## Translated

- `copy.lisp` -> `copying.py`
- `date.lisp` (core date operations) -> `date_utils.py`
- `io.lisp` (symbol/list/string helpers) -> `io_utils.py`
- `object_hash.lisp` -> `object_hash.py`
- `run-time.lisp` -> `runtime.py`
- `tables.lisp` (intern/unintern + table wrapper) -> `tables.py`
- `new_utils.lisp` (portable list/string helpers) -> `utils.py`

## Deferred (not currently needed for Python runtime)

- Implementation-specific files: `mcl-utils.lisp`, `allegro.lisp`, `sbcl.lisp`
- Sound/UI environment files: `snd.lisp`, `vote_sounds`
- Macro-centric utilities tied to Lisp runtime model: `macros.lisp`
- Large output/props/spell frameworks that are not referenced by active Python modules
