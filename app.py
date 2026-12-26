import csv
import io
import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv
from flask import (
    Flask, Response, jsonify, redirect,
    render_template, request, session
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret")

APP_ID = os.getenv("INSTAGRAM_APP_ID")
APP_SECRET = os.getenv("INSTAGRAM_APP_SECRET")
REDIRECT_URI = os.getenv("INSTAGRAM_REDIRECT_URI")

AUTH_URL = "https://api.instagram.com/oauth/authorize"
TOKEN_URL = "https://api.instagram.com/oauth/access_token"
GRAPH_URL = "https://graph.instagram.com"

QUEUE_FILE = Path("report_queue.json")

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
    "oauth_token": None,
    "oauth_user_id": None,
    "media": [],
    "logs": [],
}

lock = threading.RLock()
report_queue = []


def log(message):
    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "msg": str(message)
    }
    with lock:
        state["logs"].insert(0, entry)
        state["logs"] = state["logs"][:100]


def save_queue():
    with lock:
        QUEUE_FILE.write_text(
            json.dumps(report_queue, indent=2),
            encoding="utf-8"
        )


def load_queue():
    if QUEUE_FILE.exists():
        try:
            data = json.loads(
                QUEUE_FILE.read_text(encoding="utf-8")
            )
            if isinstance(data, list):
                with lock:
                    report_queue.clear()
                    report_queue.extend(data)
        except Exception as e:
            log(f"Queue load error: {e}")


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


def fetch_media(token):
    response = requests.get(
        f"{GRAPH_URL}/me/media",
        params={
            "fields": (
                "id,caption,media_type,media_url,"
                "permalink,timestamp"
            ),
            "access_token": token,
            "limit": 20
        },
        timeout=15
    )

    response.raise_for_status()
    return response.json().get("data", [])


def fetch_profile(token):
    response = requests.get(
        f"{GRAPH_URL}/me",
        params={
            "fields": "id,user_id,username,account_type",
            "access_token": token
        },
        timeout=15
    )

    response.raise_for_status()
    return response.json()


def refresh_media(count_cycle: bool = False):
    with lock:
        token = state["oauth_token"]

    if not token:
        raise ValueError("Instagram OAuth login required")

    media = fetch_media(token)

    with lock:
        state["media"] = media
        if count_cycle:
            state["cycles"] += 1

    log(f"Media refreshed: {len(media)} items")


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

            should_fetch = state["countdown"] <= 0.0
            if should_fetch:
                state["countdown"] = float(state["interval"])

        if should_fetch:
            try:
                refresh_media(count_cycle=True)
            except Exception as e:
                log(f"Refresh error: {e}")


threading.Thread(
    target=background_ticker,
    daemon=True
).start()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def login():
    if not APP_ID or not REDIRECT_URI:
        return "Instagram OAuth configuration missing", 500

    params = {
        "client_id": APP_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "user_profile,user_media",
        "response_type": "code"
    }

    return redirect(
        AUTH_URL + "?" + urlencode(params)
    )


@app.route("/oauth/callback")
def oauth_callback():
    code = request.args.get("code")

    if not code:
        return "Missing authorization code", 400

    response = requests.post(
        TOKEN_URL,
        data={
            "client_id": APP_ID,
            "client_secret": APP_SECRET,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "code": code
        },
        timeout=15
    )

    if response.status_code != 200:
        return "Instagram token exchange failed", 400

    data = response.json()

    session["access_token"] = data["access_token"]

    with lock:
        state["oauth_token"] = data["access_token"]
        state["oauth_user_id"] = data.get("user_id")

    log("Instagram OAuth login successful")
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()

    with lock:
        state["oauth_token"] = None
        state["oauth_user_id"] = None
        state["media"] = []
        state["running"] = False
        state["countdown"] = 0.0
        state["elapsed"] = 0.0
        state["cycles"] = 0

    log("Logged out")
    return redirect("/")


@app.route("/state")
def get_state():
    with lock:
        elapsed = int(state["elapsed"])
        countdown = (
            max(0.0, round(state["countdown"], 1))
            if state["running"]
            else 0.0
        )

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
            "authenticated": bool(state["oauth_token"]),
            "user": {
                "id": state["oauth_user_id"]
            } if state["oauth_user_id"] else {},
            "media": list(state["media"]),
            "logs": list(state["logs"][:50]),
            "report_queue_count": len(report_queue),
            "queue_summary": get_queue_summary(),
            "queue_items": list(reversed(report_queue[-25:])),
        }

    return jsonify(payload)


@app.route("/start", methods=["POST"])
def start():
    data = request.get_json(silent=True) or {}

    try:
        interval = max(1, min(3600, int(data.get("interval", 10))))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid interval"}), 400

    token = session.get("access_token")

    if not token:
        with lock:
            token = state["oauth_token"]

    if not token:
        return jsonify({
            "error": "Instagram OAuth login required"
        }), 401

    with lock:
        state["oauth_token"] = token
        state["interval"] = interval
        state["countdown"] = float(interval)
        state["elapsed"] = 0.0
        state["cycles"] = 0
        state["running"] = True

    log(f"Live media refresh started: {interval} seconds")

    try:
        refresh_media(count_cycle=False)
    except Exception as e:
        log(f"Initial refresh error: {e}")

    return jsonify({
        "status": "started",
        "interval": interval
    })


@app.route("/stop", methods=["POST"])
def stop():
    with lock:
        state["running"] = False

    log("Live refresh stopped")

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
            return jsonify({
                "count": len(report_queue),
                "items": list(report_queue)
            })

    data = request.get_json(silent=True) or {}

    reason = str(data.get("reason", "")).strip().lower()
    target_url = str(data.get("target_url", "")).strip()
    notes = str(data.get("notes", "")).strip()

    if reason not in REPORT_REASONS:
        return jsonify({"error": "Invalid reason"}), 400

    if not target_url.startswith("https://www.instagram.com/"):
        return jsonify({"error": "Invalid Instagram URL"}), 400

    with lock:
        entry = {
            "id": len(report_queue) + 1,
            "target_url": target_url,
            "reason": reason,
            "reason_label": REPORT_REASONS[reason],
            "notes": notes,
            "status": "queued_for_manual_review",
            "created_at": datetime.now().isoformat()
        }

        report_queue.append(entry)

    save_queue()
    log(f"Manual review queued: {reason}")

    return jsonify({
        "status": "queued",
        "entry": entry
    }), 201


@app.route("/report-queue/export.csv")
def export_queue():
    with lock:
        rows = list(report_queue)

    output = io.StringIO()

    fields = [
        "id", "target_url", "reason",
        "reason_label", "notes", "status",
        "created_at"
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=report_queue.csv"
        }
    )


@app.route("/profile")
def profile():
    token = session.get("access_token")

    if not token:
        return jsonify({"error": "Login required"}), 401

    try:
        return jsonify(fetch_profile(token))
    except requests.RequestException as e:
        return jsonify({"error": str(e)}), 502


@app.route("/refresh", methods=["POST"])
def manual_refresh():
    try:
        refresh_media(count_cycle=False)
        return jsonify({"status": "success"})
    except Exception as e:
        log(f"Manual refresh error: {e}")
        return jsonify({"error": str(e)}), 502


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True
    )
