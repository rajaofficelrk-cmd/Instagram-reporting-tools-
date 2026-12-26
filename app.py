import csv
import io
import json
import os
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret")

DEFAULT_DIR = Path("/tmp") if Path("/tmp").exists() else Path(".")
COOKIE_FILE = Path(os.getenv("IG_COOKIE_FILE", str(DEFAULT_DIR / "ig_cookie.json")))
QUEUE_FILE = Path(os.getenv("IG_REPORT_QUEUE_FILE", str(DEFAULT_DIR / "report_queue.json")))

REPORT_REASONS = {
    "spam": "Spam",
    "scam": "Scam or Fraud",
    "bullying": "Bullying or Harassment",
    "hate_speech": "Hate Speech or Symbols",
    "violence": "Violence",
    "false_info": "False Information",
    "impersonation": "Impersonation",
    "ip_violation": "Intellectual Property",
    "nudity": "Nudity or Sexual Activity",
    "self_harm": "Self-Injury Content",
    "illegal_goods": "Illegal Goods",
    "something_else": "Something Else",
}

state = {
    "running": False,
    "interval": 10,
    "countdown": 10.0,
    "elapsed": 0.0,
    "cycles": 0,
    "cookie_data": {
        "raw": "",
        "jar": {},
        "user_id": "",
        "updated_at": None,
    },
    "target": {
        "url": "",
        "reason": "bullying",
        "notes": "",
    },
    "logs": [],
}

lock = threading.RLock()
report_queue = []
last_tick = time.monotonic()


def log(message):
    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "msg": str(message),
    }
    with lock:
        state["logs"].insert(0, entry)
        state["logs"] = state["logs"][:100]


def parse_cookie_string(raw_cookie):
    jar = {}
    for part in (raw_cookie or "").split(";"):
        part = part.strip()
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        jar[key.strip()] = unquote(value.strip())
    return jar


def save_cookie():
    with lock:
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)
        COOKIE_FILE.write_text(
            json.dumps(state["cookie_data"], indent=2),
            encoding="utf-8",
        )


def load_cookie():
    if not COOKIE_FILE.exists():
        return

    try:
        data = json.loads(COOKIE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            raw = data.get("raw", "")
            jar = data.get("jar") or parse_cookie_string(raw)

            with lock:
                state["cookie_data"] = {
                    "raw": raw,
                    "jar": jar,
                    "user_id": str(data.get("user_id") or ""),
                    "updated_at": data.get("updated_at"),
                }
    except Exception as exc:
        log(f"Cookie load error: {exc}")


def save_queue_locked():
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = QUEUE_FILE.with_suffix(".tmp")
    temp_file.write_text(
        json.dumps(report_queue, indent=2),
        encoding="utf-8",
    )
    temp_file.replace(QUEUE_FILE)


def load_queue():
    if not QUEUE_FILE.exists():
        return

    try:
        data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            with lock:
                report_queue.extend(data)
    except Exception as exc:
        log(f"Queue load error: {exc}")


load_cookie()
load_queue()


def valid_instagram_url(url):
    try:
        parsed = urlparse(url)
        return (
            parsed.scheme == "https"
            and parsed.hostname in (
                "instagram.com",
                "www.instagram.com",
            )
        )
    except Exception:
        return False


def get_queue_summary():
    with lock:
        by_reason = {}
        by_status = {}

        for item in report_queue:
            reason = item.get("reason", "unknown")
            status = item.get("status", "unknown")

            by_reason[reason] = by_reason.get(reason, 0) + 1
            by_status[status] = by_status.get(status, 0) + 1

        return {
            "total": len(report_queue),
            "by_reason": by_reason,
            "by_status": by_status,
        }


def add_queue_entry(target_url, reason, notes="", cycle=0):
    if reason not in REPORT_REASONS:
        raise ValueError("Invalid reason")

    if not valid_instagram_url(target_url):
        raise ValueError("Invalid Instagram URL")

    with lock:
        entry = {
            "id": uuid.uuid4().hex[:12],
            "target_url": target_url,
            "reason": reason,
            "reason_label": REPORT_REASONS[reason],
            "notes": notes,
            "cycle": cycle,
            "status": "queued_for_manual_review",
            "created_at": datetime.now().isoformat(
                timespec="seconds"
            ),
        }

        report_queue.append(entry)
        save_queue_locked()

    log(f"Queued for manual review: #{cycle} ({reason})")
    return entry


def background_ticker():
    global last_tick

    while True:
        time.sleep(0.1)
        now = time.monotonic()

        try:
            with lock:
                if not state["running"]:
                    last_tick = now
                    continue

                delta = max(0.0, min(2.0, now - last_tick))
                last_tick = now

                state["elapsed"] += delta
                state["countdown"] -= delta

                should_tick = state["countdown"] <= 0

                if should_tick:
                    interval = state["interval"]
                    state["countdown"] = float(interval)
                    state["cycles"] += 1
                    cycle = state["cycles"]
                    target = dict(state["target"])
                else:
                    cycle = 0
                    target = None

            if should_tick:
                if target and valid_instagram_url(target.get("url", "")):
                    add_queue_entry(
                        target_url=target["url"],
                        reason=target.get("reason", "bullying"),
                        notes=target.get("notes", ""),
                        cycle=cycle,
                    )
                else:
                    log(f"Refresh cycle #{cycle} completed")
        except Exception as exc:
            log(f"Ticker error: {exc}")


threading.Thread(
    target=background_ticker,
    daemon=True,
).start()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/cookie-login", methods=["GET", "POST", "DELETE"])
def cookie_login():
    if request.method == "GET":
        with lock:
            jar = state["cookie_data"]["jar"]
            return jsonify({
                "authenticated": bool(jar.get("sessionid")),
                "user_id": state["cookie_data"]["user_id"],
                "updated_at": state["cookie_data"]["updated_at"],
            })

    if request.method == "DELETE":
        with lock:
            state["cookie_data"] = {
                "raw": "",
                "jar": {},
                "user_id": "",
                "updated_at": None,
            }
            state["running"] = False

        save_cookie()
        log("Session cleared")
        return jsonify({"status": "cleared"})

    data = request.get_json(silent=True) or {}
    raw = str(data.get("raw_cookie", "")).strip()
    jar = parse_cookie_string(raw)

    if not jar.get("sessionid"):
        return jsonify({"error": "Session cookie missing"}), 400

    now = datetime.now().isoformat(timespec="seconds")

    with lock:
        state["cookie_data"] = {
            "raw": raw,
            "jar": jar,
            "user_id": str(jar.get("ds_user_id", "")),
            "updated_at": now,
        }

    save_cookie()
    log("Session information saved")

    return jsonify({"status": "saved"})


@app.route("/state")
def get_state():
    with lock:
        elapsed = int(state["elapsed"])
        jar = state["cookie_data"]["jar"]

        payload = {
            "running": state["running"],
            "interval": state["interval"],
            "countdown": round(max(0, state["countdown"]), 1),
            "elapsed": (
                f"{elapsed // 3600:02d}:"
                f"{(elapsed % 3600) // 60:02d}:"
                f"{elapsed % 60:02d}"
            ),
            "cycles": state["cycles"],
            "authenticated": bool(jar.get("sessionid")),
            "cookie": {
                "ready": bool(jar.get("sessionid")),
                "user_id": state["cookie_data"]["user_id"],
                "updated_at": state["cookie_data"]["updated_at"],
            },
            "target": dict(state["target"]),
            "logs": list(state["logs"][:50]),
            "report_queue_count": len(report_queue),
            "queue_summary": get_queue_summary(),
            "queue_items": list(reversed(report_queue[-25:])),
        }

    return jsonify(payload)


@app.route("/start", methods=["POST"])
def start():
    global last_tick

    data = request.get_json(silent=True) or {}

    try:
        interval = max(1, min(3600, int(data.get("interval", 10))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid interval"}), 400

    target_url = str(data.get("target_url", "")).strip()
    reason = str(data.get("reason", "bullying")).strip().lower()
    notes = str(data.get("notes", "")).strip()

    if target_url and not valid_instagram_url(target_url):
        return jsonify({"error": "Invalid Instagram URL"}), 400

    if reason not in REPORT_REASONS:
        return jsonify({"error": "Invalid reason"}), 400

    with lock:
        state["target"] = {
            "url": target_url,
            "reason": reason,
            "notes": notes,
        }

        state["interval"] = interval
        state["countdown"] = float(interval)
        state["elapsed"] = 0.0
        state["cycles"] = 0
        state["running"] = True
        last_tick = time.monotonic()

    log(f"Live dashboard timer started: {interval}s")

    return jsonify({
        "status": "started",
        "interval": interval,
        "countdown": interval,
    })


@app.route("/stop", methods=["POST"])
def stop():
    with lock:
        state["running"] = False
        state["countdown"] = float(state["interval"])

    log("Live timer stopped")
    return jsonify({"status": "stopped"})


@app.route("/report-reasons")
def get_report_reasons():
    return jsonify(REPORT_REASONS)


@app.route("/report-queue", methods=["GET", "POST", "DELETE"])
def manage_queue():
    if request.method == "GET":
        with lock:
            return jsonify({
                "count": len(report_queue),
                "items": list(report_queue),
            })

    if request.method == "DELETE":
        with lock:
            report_queue.clear()
            save_queue_locked()

        log("Manual review queue cleared")
        return jsonify({"status": "cleared"})

    data = request.get_json(silent=True) or {}

    reason = str(data.get("reason", "")).strip().lower()
    target_url = str(data.get("target_url", "")).strip()
    notes = str(data.get("notes", "")).strip()

    if reason not in REPORT_REASONS:
        return jsonify({"error": "Invalid reason"}), 400

    if not valid_instagram_url(target_url):
        return jsonify({"error": "Invalid Instagram URL"}), 400

    entry = add_queue_entry(target_url, reason, notes)

    return jsonify({
        "status": "queued_for_manual_review",
        "entry": entry,
    }), 201


@app.route("/report-queue/export.csv")
def export_queue():
    with lock:
        rows = list(report_queue)

    output = io.StringIO()

    fields = [
        "id",
        "target_url",
        "reason",
        "reason_label",
        "notes",
        "cycle",
        "status",
        "created_at",
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=fields,
        extrasaction="ignore",
    )

    writer.writeheader()
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=report_queue.csv"
        },
    )


@app.route("/health")
def health():
    return jsonify({
        "status": "online",
        "time": datetime.now().isoformat(),
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False,
        threaded=True,
    )
