# Demo web app: a coding-agent style page with the "ultraRoute" model option, plus slides.
# Written by Claude at David's request (MVP, 2026-12-14). Run from build/option-8/:
#     .venv\Scripts\python.exe web\server.py
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from router8.encoder_router import MAX_CHARS, EncoderRouter  # noqa: E402

RATE_LIMIT = 20        # route requests per IP...
RATE_WINDOW = 60       # ...per this many seconds

app = Flask(__name__, template_folder="templates")
router = EncoderRouter()
calls = defaultdict(deque)


def rate_limited(ip, store=calls, limit=RATE_LIMIT):
    now = time.time()
    q = store[ip]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


@app.get("/")
def index():
    return render_template("index.html", max_chars=MAX_CHARS)


@app.get("/slides")
def slides():
    return render_template("slides.html")


@app.post("/api/route")
def api_route():
    if rate_limited(request.remote_addr or "?"):
        return jsonify(error=f"Too many requests: limit is {RATE_LIMIT} per {RATE_WINDOW} s."), 429
    data = request.get_json(silent=True) or {}
    message = data.get("message")
    try:
        r = router.route(message)
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(tier=r.tier, model=r.model, confidence=r.confidence,
                   tier_probs=r.tier_probs, fields=r.fields)


if __name__ == "__main__":
    import os
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8600)), debug=False)
