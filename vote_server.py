"""
vote_server.py - lightweight Flask API for the VOTE-Python frontend.

Usage:
    pip install flask
    python vote_server.py

Place this file alongside vote.py and vote_frontend.html, then open
http://localhost:5000 in your browser.

The simulator is loaded ONCE at startup (about ~1 second) and reused for
every request, so each call to /api/vote returns in a few milliseconds.
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import threading
import traceback
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

# Allow `python vote_server.py` to import siblings (vote.py etc.) regardless
# of the user's cwd.
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from db.data_loaders import initialize_system  # noqa: E402
from gen.specials_gen import set_pick_mode  # noqa: E402
from pol.cg import VOTESimulator  # noqa: E402
from vote import (  # noqa: E402
    render_basic,
    render_verbose_trace,
    resolve,
)

FRONTEND = os.path.join(HERE, "vote_frontend.html")

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Lazy, thread-safe simulator bootstrap (so the first /api/vote is fast)
# ---------------------------------------------------------------------------

_sim_lock = threading.Lock()
_simulator: VOTESimulator | None = None
_manager: Any = None


def _ensure_simulator() -> tuple[Any, VOTESimulator]:
    global _simulator, _manager
    if _simulator is not None and _manager is not None:
        return _manager, _simulator
    with _sim_lock:
        if _simulator is None or _manager is None:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _manager = initialize_system()
                _simulator = VOTESimulator(_manager)
            # Stable English wording for repeated runs.
            set_pick_mode("first")
    return _manager, _simulator


# ---------------------------------------------------------------------------
# Response helpers
# ---------------------------------------------------------------------------

def _attr(obj: Any, name: str, default: Any = None) -> Any:
    return getattr(obj, name, default) if obj is not None else default


def _clean_explanation(raw: str | None) -> str:
    text = (raw or "").rstrip()
    if text.startswith("English rationale:"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
    return text.strip()


def _vote_class(result: Any) -> str:
    if not result:
        return "abs"
    s = str(result).upper()
    if s in {"FOR", "YEA", "YES"}:
        return "yea"
    if s in {"AGN", "NAY", "NO"}:
        return "nay"
    return "abs"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    if not os.path.exists(FRONTEND):
        return f"vote_frontend.html not found. Expected it at: {FRONTEND}", 404
    return send_from_directory(HERE, "vote_frontend.html")


@app.route("/api/health")
def health():
    try:
        manager, _ = _ensure_simulator()
        members = len(manager.databases.get("MEMBERS").all_items)
        bills = len(manager.databases.get("BILLS").all_items)
        return jsonify({"ok": True, "members": members, "bills": bills})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/vote", methods=["POST"])
def run_vote():
    data = request.get_json(silent=True) or {}
    member_token = (data.get("member") or "").strip()
    bill_token = (data.get("bill") or "").strip()
    quiet = bool(data.get("quiet", False))

    # Empty pings (used by the frontend on page load) just confirm the
    # simulator is ready without resolving anything.
    if not member_token and not bill_token:
        try:
            _ensure_simulator()
            return jsonify({"ok": True, "ready": True})
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    if not member_token or not bill_token:
        return jsonify({"error": "Both member and bill are required."}), 400

    try:
        manager, simulator = _ensure_simulator()
    except Exception as exc:
        return jsonify({"error": f"Failed to initialise simulator: {exc}"}), 500

    try:
        member, bill = resolve(manager, member_token, bill_token)
    except SystemExit as exc:
        return jsonify({"error": str(exc) or "Could not resolve member or bill."}), 404
    except Exception as exc:
        return jsonify({"error": f"Lookup failed: {exc}"}), 500

    member_symbol = _attr(member, "symbol")
    bill_symbol = _attr(bill, "symbol")

    try:
        # `vote()` writes a single "." progress dot to stdout; capture and discard.
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            decision = simulator.vote(member_symbol, bill_symbol, verbose=False)
    except Exception as exc:
        return jsonify({
            "error": f"Vote simulation failed: {exc}",
            "trace": traceback.format_exc(),
        }), 500

    if decision is None:
        return jsonify({"error": "Simulator returned no decision."}), 500

    strategy = _attr(decision, "strategy")
    strategy_name = _attr(strategy, "name", None) if strategy else None
    result = _attr(decision, "result")

    explanation = _clean_explanation(_attr(decision, "explanation", ""))

    # Render the LISP-equivalent verbose trace and the compact basic summary.
    try:
        verbose_trace = render_verbose_trace(decision, member, bill)
    except Exception:
        verbose_trace = ""
    try:
        basic = render_basic(decision, member, bill)
    except Exception:
        basic = ""

    payload = {
        "ok": True,
        "result": str(result) if result is not None else None,
        "vote_class": _vote_class(result),
        "strategy": strategy_name,
        "member": {
            "name": _attr(member, "name"),
            "symbol": member_symbol,
            "party": _attr(member, "party"),
            "district": _attr(member, "district"),
        },
        "bill": {
            "name": _attr(bill, "name"),
            "bnumber": _attr(bill, "bnumber"),
            "symbol": bill_symbol,
            "english": _attr(bill, "english"),
        },
        "explanation": explanation,
        "trace": verbose_trace,
        "basic": basic,
        # Legacy field consumed by older versions of the frontend.
        "output": basic if quiet else verbose_trace,
    }
    return jsonify(payload)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"vote_frontend.html -> {FRONTEND} ({'found' if os.path.exists(FRONTEND) else 'MISSING'})")
    print("Bootstrapping VOTE simulator (one-time)...")
    try:
        _ensure_simulator()
        print("Simulator ready.")
    except Exception as exc:
        print(f"Simulator failed to load: {exc}")
    print(f"VOTE server running -> http://localhost:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)
