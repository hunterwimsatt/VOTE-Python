# QBC (Quantity-Based Choice)

This package is the Python translation target for `lisp/qbc/*` and `lisp/qbc/data/*`.

## Why it is called QBC

There is no explicit long-form expansion string in the Lisp sources, but the code strongly indicates **Quantity-Based Choice**:

- Core class is `quantity` (`lisp/qbc/qbc.lisp`).
- Main decision flow is `choose` / `choice` over options (`lisp/qbc/choose.lisp`, `lisp/qbc/choice.lisp`).
- Preferences are expressed as HIGH/LOW polarity over quantities (`lisp/qbc/preference.lisp`).
- Core evaluator functions are named `qbc-arithmetic`, `qbc-plus`, `qbc-minus` (`lisp/qbc/qbc.lisp`).

So `QBC` appears to be the sub-system for making choices based on weighted quantity preferences.

## What was translated now

- Data translator: `qbc/translate_data.py`
- Data loader: `qbc/loader.py`
- Typed models: `qbc/models.py`
- Logic core: `qbc/core.py`
- Choice engine: `qbc/engine.py`
- Lisp-name compatibility modules:
	- `qbc/qbc.py`
	- `qbc/agent.py`
	- `qbc/preference.py`
	- `qbc/option.py`
	- `qbc/datum.py`
	- `qbc/choose.py`
	- `qbc/choice.py`
	- `qbc/load_qbc.py`
- Generated JSON data: `qbc/data/quantity.json`, `qbc/data/option.json`, `qbc/data/agent.json`, `qbc/data/meta.json`

## Runtime wiring

QBC is now wired into system bootstraps and available as `manager.qbc` when using:

- `db.data_loaders.initialize_system`
- `pol.operations.init_operations`
- `pol.load_pol.init_pol`

## Regenerating translated data

Run:

`c:/Users/hunte/OneDrive/Desktop/AllCode/Github/VOTE-Python/.venv/bin/python.exe qbc/translate_data.py`
