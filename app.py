import csv
import io
import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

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


def log(message):
    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "msg": str(message),
    }
    with lock:
        state["logs"].insert(0, entry)
        state["logs"] = state["logs"][:100]


def parse_cookie_string(raw_cookie: str) -> dict:
    jar = {}
    for part in (raw_cookie or "").split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        jar[k.strip()] = unquote(v.strip())
    return jar


def save_cookie():
    with lock:
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)
        COOKIE_FILE.write_text(json.dumps(state["cookie_data"], indent=2), encoding="utf-8")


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
                    "user_id": str(data.get("user_id") or jar.get("ds_user_id") or ""),
                    "updated_at": data.get("updated_at"),
                }
    except Exception as e:
        log(f"Cookie load error: {e}")


def save_queue():
    with lock:
        QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
        QUEUE_FILE.write_text(json.dumps(report_queue, indent=2), encoding="utf-8")


def load_queue():
    if not QUEUE_FILE.exists():
        return
    try:
        data = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            with lock:
                report_queue.clear()
                report_queue.extend(data)
    except Exception as e:
        log(f"Queue load error: {e}")


load_cookie()
load_queue()


def get_queue_summary():
    with lock:
        by_reason = {}
        by_status = {}
        for item in report_queue:
            r = item.get("reason") or "unknown"
            s = item.get("status") or "unknown"
            by_reason[r] = by_reason.get(r, 0) + 1
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total": len(report_queue),
            "by_reason": by_reason,
            "by_status": by_status,
        }


def verify_cookie_session(jar: dict) -> dict:
    if not jar.get("sessionid"):
        raise ValueError("Cookie me sessionid zaroori hai")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "X-IG-App-ID": "936619743392459",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.instagram.com/",
    }
    if jar.get("csrftoken"):
        headers["X-CSRFToken"] = jar["csrftoken"]

    uid = str(jar.get("ds_user_id") or "").strip()
    username = ""
    if uid.isdigit():
        try:
            resp = requests.get(
                f"https://www.instagram.com/api/v1/users/{uid}/info/",
                headers=headers,
                cookies=jar,
                timeout=10,
            )
            if resp.ok:
                user = (resp.json() or {}).get("user") or {}
                username = user.get("username") or ""
        except Exception:
            pass

    return {"user_id": uid, "username": username}


def add_queue_entry(target_url: str, reason: str, notes: str = "", cycle: int = 0):
    with lock:
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))
        cookie_uid = state["cookie_data"].get("user_id", "")
        entry = {
            "id": len(report_queue) + 1,
            "target_url": target_url,
            "reason": reason,
            "reason_label": REPORT_REASONS[reason],
            "notes": notes,
            "actor_user_id": cookie_uid,
            "cookie_ready": cookie_ready,
            "cycle": cycle,
            "status": "queued_for_manual_review",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        report_queue.append(entry)
    save_queue()
    return entry


def background_ticker():
    last_tick = time.monotonic()

    while True:
        time.sleep(0.2)
        now = time.monotonic()

        with lock:
            if not state["running"]:
                last_tick = now
                continue

            delta = max(0.0, now - last_tick)
            last_tick = now

            state["elapsed"] += delta
            state["countdown"] = max(0.0, state["countdown"] - delta)

            should_tick = state["countdown"] <= 0.0
            if should_tick:
                state["cycles"] += 1
                cycle_num = state["cycles"]
                state["countdown"] = float(state["interval"])
                target = dict(state["target"])
            else:
                cycle_num = 0
                target = None

        if should_tick and target and target.get("url"):
            entry = add_queue_entry(
                target_url=target["url"],
                reason=target.get("reason") or "spam",
                notes=target.get("notes") or "",
                cycle=cycle_num,
            )
            log(f"Cycle #{cycle_num} queued ({entry['reason']}) -> {entry['target_url']}")


threading.Thread(target=background_ticker, daemon=True).start()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/cookie-login", methods=["POST", "DELETE"])
def cookie_login():
    if request.method == "DELETE":
        with lock:
            state["cookie_data"] = {"raw": "", "jar": {}, "user_id": "", "updated_at": None}
            state["running"] = False
        save_cookie()
        log("Cookie cleared")
        return jsonify({"status": "cleared"})

    data = request.get_json(silent=True) or {}
    raw_cookie = str(data.get("raw_cookie", "")).strip()
    jar = parse_cookie_string(raw_cookie)
    if not jar.get("sessionid"):
        return jsonify({"error": "Cookie me sessionid zaroori hai"}), 400

    info = verify_cookie_session(jar)
    now_str = datetime.now().isoformat(timespec="seconds")

    with lock:
        state["cookie_data"] = {
            "raw": raw_cookie,
            "jar": jar,
            "user_id": info["user_id"],
            "updated_at": now_str,
        }
    save_cookie()
    log(f"Logged in via cookie (uid={info['user_id'] or 'unknown'}, user={info['username'] or 'n/a'})")
    return jsonify({"status": "logged_in", "user_id": info["user_id"], "username": info["username"]})


@app.route("/state")
def get_state():
    with lock:
        elapsed = int(state["elapsed"])
        countdown = max(0.0, round(state["countdown"], 1)) if state["running"] else 0.0
        jar = state["cookie_data"].get("jar") or {}
        cookie_ready = bool(jar.get("sessionid"))

        payload = {
            "running": state["running"],
            "interval": state["interval"],
            "countdown": countdown,
            "elapsed": (
                f"{elapsed // 3600:02d}:"
                f"{(elapsed % 3600) // 60:02d}:"
                f"{elapsed % 60:02d}"
            ),
            "cycles": state["cycles"],
            "authenticated": cookie_ready,
            "cookie": {
                "ready": cookie_ready,
                "user_id": state["cookie_data"].get("user_id", ""),
                "updated_at": state["cookie_data"].get("updated_at"),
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
    data = request.get_json(silent=True) or {}

    raw_cookie = str(data.get("raw_cookie", "")).strip()
    if raw_cookie:
        jar = parse_cookie_string(raw_cookie)
        if not jar.get("sessionid"):
            return jsonify({"error": "Cookie me sessionid zaroori hai"}), 400
        info = verify_cookie_session(jar)
        with lock:
            state["cookie_data"] = {
                "raw": raw_cookie,
                "jar": jar,
                "user_id": info["user_id"],
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }
        save_cookie()

    with lock:
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))

    if not cookie_ready:
        return jsonify({"error": "Pehle single ID cookie paste karke login karein"}), 401

    try:
        interval = max(1, min(3600, int(data.get("interval", 10))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid interval"}), 400

    target_url = str(data.get("target_url") or state["target"].get("url") or "").strip()
    reason = str(data.get("reason") or state["target"].get("reason") or "spam").strip().lower()
    notes = str(data.get("notes") if "notes" in data else state["target"].get("notes") or "").strip()

    if reason not in REPORT_REASONS:
        reason = "spam"
    if target_url and not target_url.startswith("https://www.instagram.com/"):
        return jsonify({"error": "Invalid Instagram URL"}), 400

    with lock:
        state["target"] = {"url": target_url, "reason": reason, "notes": notes}
        state["interval"] = interval
        state["countdown"] = float(interval)
        state["elapsed"] = 0.0
        state["cycles"] = 0
        state["running"] = True

    log(f"Started live loop ({interval}s)")
    return jsonify({"status": "started", "interval": interval})


@app.route("/stop", methods=["POST"])
def stop():
    with lock:
        state["running"] = False
    log("Stopped live loop")
    return jsonify({"status": "stopped"})


@app.route("/report-reasons")
def get_report_reasons():
    return jsonify(REPORT_REASONS)


@app.route("/report-queue", methods=["GET", "POST", "DELETE"])
def manage_queue():
    if request.method == "DELETE":
        with lock:
            report_queue.clear()
        save_queue()
        log("Report queue cleared")
        return jsonify({"status": "cleared", "count": 0})

    if request.method == "GET":
        with lock:
            return jsonify({"count": len(report_queue), "items": list(report_queue)})

    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason", "")).strip().lower()
    target_url = str(data.get("target_url", "")).strip()
    notes = str(data.get("notes", "")).strip()

    if reason not in REPORT_REASONS:
        return jsonify({"error": "Invalid reason"}), 400
    if not target_url.startswith("https://www.instagram.com/"):
        return jsonify({"error": "Invalid Instagram URL"}), 400

    with lock:
        state["target"] = {"url": target_url, "reason": reason, "notes": notes}
        cycle_num = state["cycles"]

    entry = add_queue_entry(target_url=target_url, reason=reason, notes=notes, cycle=cycle_num)
    log(f"Manual review queued: {reason}")
    return jsonify({"status": "queued", "entry": entry}), 201


@app.route("/report-queue/export.csv")
def export_queue():
    with lock:
        rows = list(report_queue)

    output = io.StringIO()
    fields = [
        "id", "target_url", "reason", "reason_label",
        "notes", "actor_user_id", "cookie_ready",
        "cycle", "status", "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=report_queue.csv"},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
