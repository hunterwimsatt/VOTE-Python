# VOTE-Python

Python migration of Stephen Slade's Lisp VOTE program.

## Migration status

- Core policy simulation (`pol/`) translated and wired.
- Language generation (`gen/`) translated and wired to decision explanations.
- QBC subsystem (`qbc/`) translated and loaded through manager bootstrap.
- Portable Lisp utility layer translated to [utils](utils/README.md).
- Legacy votedata (`lisp/votedata`) now has a translator to JSON in `db/data/`.

## Utility translation (`lisp/utils` -> `utils/`)

The new [utils](utils/README.md) package provides portable equivalents for:

- copy helpers
- date arithmetic and formatting helpers
- object hash/unhash registry
- io symbol/list/string helpers
- table intern/unintern helpers
- timing helper (`run_timed`)
- list/string helper utilities

Compatibility integrations were added to translated database scaffolding modules in:

- [db/dbs/record.py](db/dbs/record.py)
- [db/dbs/pers.py](db/dbs/pers.py)
- [db/dbs/task.py](db/dbs/task.py)
- [db/dbs/sched.py](db/dbs/sched.py)

## Quick checks

Run translated legacy checks:

```bash
python -m unittest discover -s tests/legacy_lisp -p "test_*.py"
```

Translate votedata files (`district*`, `vp*`) into JSON:

```bash
python db/translate_votedata.py
```

Generated outputs:

- `db/data/district.json`
- `db/data/vp.json`
- `db/data/votedata_meta.json`

## Root-level Lisp translations

Top-level `lisp/*.lisp` entry files now have Python equivalents at repo root:

- `load_vote.py` / `load_vote_old.py`
- `load_utils.py`
- `myload.py`
- `loaddata.py` / `loaddataold.py`
- `boole.py`, `romans.py`, `trig.py`, `test.py`, `sbclrc.py`

Run the high-level bootstrap:

```bash
python load_vote.py
```

## Interactive DB shell (Lisp-style)

Launch the Python database shell:

```bash
python vote_cli.py db-shell
```

Optional startup DB context:

```bash
python vote_cli.py db-shell --start-db MEMBERS
```

Inside shell:

- `help` or `?` to list commands
- `dbase BILLS` / `dbase MEMBERS` to change context
- `headers` then select with `1-5`
- `display` to inspect selected records
- `quit` to exit

## Simulate a vote from CLI

Run one decision simulation:

```bash
python vote_cli.py vote --member UDALL --bill HR-2978
```

Inputs can be symbol/name for member and symbol/bnumber/name for bill.
Member lookup also accepts surname shorthand when unique (e.g. `UDALL`).

Quiet summary mode:

```bash
python vote_cli.py vote --member "Morris K. Udall" --bill "Flag Desecration" --quiet
```

Troubleshooting mode (prints stance/strategy diagnostics):

```bash
python vote_cli.py vote --member UDALL --bill HR-2978 --diagnose --quiet
```