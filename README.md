# VOTE-Python

Python migration of Stephen Slade's Lisp VOTE program. Verified at **100% parity**
with LISP across all 2,335 evaluable member/bill pairs (result + strategy).

## Quick start

### 1. Set up

```bash
git clone <this-repo>
cd VOTE-Python
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install flask          # only needed for the web UI
```

No third-party packages are required for the simulator itself; the JSON data
files in `db/data/` are read directly.

### 2. Simulate a single vote — `vote.py` (recommended)

`vote.py` is the primary CLI. It mirrors the original LISP runtime trace
line-for-line and accepts symbols, names, surnames, or bnumbers.

```bash
# LISP-equivalent verbose trace (default):
python vote.py UDALL HR-2978

# Compact summary (member, bill, result, strategy, rationale):
python vote.py UDALL HR-2978 --basic

# Stable English wording (always pick the first phrasing alternative):
python vote.py "Morris K. Udall" "Flag Desecration" --deterministic

# Suppress the database init banner:
python vote.py UDALL HR-2978 --quiet-init

# Write the rendered output to a file:
python vote.py UDALL HR-2978 --output udall_hr2978.txt
```

### 3. Alternate CLI — `vote_cli.py`

Same simulator, exposed via subcommands. Adds an interactive DB shell and
a strategy-by-strategy `--diagnose` mode useful when investigating decisions.

```bash
# One-line vote summary:
python vote_cli.py vote --member UDALL --bill HR-2978 --quiet

# Verbose internal trace + diagnostics:
python vote_cli.py vote --member UDALL --bill HR-2978 --diagnose

# Browse the underlying databases interactively:
python vote_cli.py db-shell
python vote_cli.py db-shell --start-db MEMBERS
```

### 4. Web UI — `vote_server.py` + `vote_frontend.html`

Lightweight Flask front-end. Boots the simulator once and reuses it across
requests, so each call returns in milliseconds.

```bash
pip install flask
python vote_server.py
# then open http://localhost:5000
```

Endpoints:

- `GET  /` — serves the HTML UI.
- `GET  /api/health` — readiness check (returns DB sizes).
- `POST /api/vote`   — body: `{"member": "...", "bill": "...", "quiet": false}`. Returns structured JSON with member, bill, result, strategy, English rationale, and the LISP-equivalent verbose trace.

### 5. Verify parity against the LISP reference

Two scripts are provided to confirm the Python port still matches LISP. They
require an SBCL install (the original LISP is in `lisp/`).

**Exhaustive parity sweep** (every member / bill pair, ~3 minutes):

```bash
python compare_lisp_python.py \
    --sbcl "C:\Program Files\Steel Bank Common Lisp\sbcl.exe" \
    --csv parity_report.csv \
    --exhaustive
python analyze_parity.py
```

Expected output:

```
Result matches:           2335/2335 (100.0%)
Strategy matches:         2335/2335 (100.0%)
Both match (full parity): 2335/2335 (100.0%)
```

**Single-pair English-rationale comparison** (Python vs. LISP for one vote):

```bash
python compare_explanations.py \
    --sbcl "C:\Program Files\Steel Bank Common Lisp\sbcl.exe" \
    --member UDALL --bill HR-2978 --deterministic
```

Prints both rationales side-by-side and ends with `MATCH` or `DIFF`.

### 6. Files at a glance

| File | What it is |
| --- | --- |
| `vote.py` | Primary CLI. Verbose & basic output formatters mirroring LISP. |
| `vote_cli.py` | Alternate CLI with subcommands (`vote`, `db-shell`) and `--diagnose`. |
| `vote_server.py` | Flask API; loads simulator once, serves the web UI. |
| `vote_frontend.html` | Single-page UI consumed by `vote_server.py`. |
| `compare_lisp_python.py` | Exhaustive Python-vs-LISP parity sweep, emits CSV. |
| `analyze_parity.py` | Summarises `parity_report.csv`. |
| `compare_explanations.py` | Single-pair English-rationale parity check. |
| `pol/cg.py` | The decision engine (`VOTESimulator`). |

---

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