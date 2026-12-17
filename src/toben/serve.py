"""`toben serve-stdio`: a long-lived router process for the Claude Code mod.

One JSON object per line. The model loads once, so each route is fast after that.

Out (unprompted):  {"event": "status", "text": "..."}   while downloading / loading
                   {"event": "ready"}                    the router can answer
                   {"event": "fatal", "text": "..."}     it can't start; the process exits
In:                {"id": 1, "op": "route", "text": "fix the typo in README"}
                   {"id": 2, "op": "ping"}
Out (answers):     {"id": 1, "ok": true, "result": {"tier": 1, "model": "haiku", ...}}
                   {"id": 1, "ok": false, "error": "message is empty"}
"""

import json
import os
import sys


def _send(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle(router, request: dict) -> dict:
    rid = request.get("id")
    op = request.get("op")
    try:
        if op == "ping":
            return {"id": rid, "ok": True, "result": "pong"}
        if op == "route":
            return {
                "id": rid,
                "ok": True,
                "result": router.route(request.get("text", "")).to_dict(),
            }
        return {"id": rid, "ok": False, "error": f"unknown op: {op!r}"}
    except ValueError as e:
        return {"id": rid, "ok": False, "error": str(e)}


def serve(stdin=None) -> int:
    stdin = stdin or sys.stdin
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    try:
        from toben.router import Router
        from toben.weights import ensure_weights

        folder = ensure_weights(on_progress=lambda text: _send({"event": "status", "text": text}))
        _send({"event": "status", "text": "loading the model"})
        router = Router(folder)
    except Exception as e:  # noqa: BLE001 - any failure here means the mod cannot route
        _send({"event": "fatal", "text": f"{type(e).__name__}: {e}"})
        return 1
    _send({"event": "ready"})

    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            _send({"id": None, "ok": False, "error": "not JSON"})
            continue
        _send(handle(router, request))
    return 0
