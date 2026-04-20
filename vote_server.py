"""
vote_server.py — lightweight Flask API for the VOTE-Python frontend.

Usage:
    pip install flask
    python3 vote_server.py

Place this file in the same directory as vote_cli.py and vote_frontend.html.
Then open http://localhost:5000 in your browser.
"""

import subprocess
import sys
import os
from flask import Flask, request, jsonify, send_from_directory

HERE = os.path.dirname(os.path.abspath(__file__))
VOTE_CLI = os.path.join(HERE, "vote_cli.py")
FRONTEND = os.path.join(HERE, "vote_frontend.html")

app = Flask(__name__)


@app.route("/")
def index():
    if not os.path.exists(FRONTEND):
        return f"vote_frontend.html not found. Expected it at: {FRONTEND}", 404
    return send_from_directory(HERE, "vote_frontend.html")


@app.route("/api/vote", methods=["POST"])
def run_vote():
    data = request.get_json(force=True)
    member   = (data.get("member")   or "").strip()
    bill     = (data.get("bill")     or "").strip()
    quiet    = bool(data.get("quiet",    False))
    diagnose = bool(data.get("diagnose", False))

    if not member or not bill:
        return jsonify({"error": "Both member and bill are required."}), 400

    if not os.path.exists(VOTE_CLI):
        return jsonify({"error": f"vote_cli.py not found at {VOTE_CLI}"}), 500

    cmd = [sys.executable, VOTE_CLI, "vote", "--member", member, "--bill", bill]
    if quiet:
        cmd.append("--quiet")
    if diagnose:
        cmd.append("--diagnose")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=HERE,
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        combined = stdout + ("\n" + stderr if stderr.strip() else "")
        return jsonify({
            "output":     combined,
            "stdout":     stdout,
            "stderr":     stderr,
            "returncode": proc.returncode,
        })
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Simulation timed out after 30 seconds."}), 504
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"vote_frontend.html → {FRONTEND} ({'found' if os.path.exists(FRONTEND) else 'MISSING'})")
    print(f"vote_cli.py        → {VOTE_CLI} ({'found' if os.path.exists(VOTE_CLI) else 'MISSING'})")
    print(f"VOTE server running → http://localhost:{port}")
    app.run(debug=True, port=port)