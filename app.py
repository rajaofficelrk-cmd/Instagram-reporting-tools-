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
from flask import Flask, Response, jsonify, redirect, render_template, request, session

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(24)  # set fixed key in production

# ---------- OAuth Config ----------
APP_ID = os.getenv("INSTAGRAM_APP_ID")
APP_SECRET = os.getenv("INSTAGRAM_APP_SECRET")
REDIRECT_URI = os.getenv("INSTAGRAM_REDIRECT_URI")
AUTH_URL = "https://api.instagram.com/oauth/authorize"
TOKEN_URL = "https://api.instagram.com/oauth/access_token"
GRAPH_URL = "https://graph.instagram.com"

# ---------- Single ID Cookie Config ----------
COOKIE_FILE = Path(os.getenv("IG_COOKIE_FILE", "ig_cookie.json"))
QUEUE_FILE = Path(os.getenv("IG_REPORT_QUEUE_FILE", "report_queue.json"))

# ---------- Report Reasons (Review / Queue Audit Only) ----------
REPORT_REASONS = {
    "spam": {"code": 1, "label": "Spam", "desc": "Baar-baar spam karna"},
    "scam": {"code": 2, "label": "Scam or Fraud", "desc": "Fraud ya dhokha"},
    "bullying": {"code": 3, "label": "Bullying or Harassment", "desc": "Pareshan karna"},
    "hate_speech": {"code": 4, "label": "Hate Speech or Symbols", "desc": "Nafrat bhari baatein"},
    "violence": {"code": 5, "label": "Violence or Dangerous Organizations", "desc": "Hinsa ko badhava dena"},
    "false_info": {"code": 6, "label": "False Information", "desc": "Galat jaankari"},
    "impersonation": {"code": 7, "label": "Pretending to Be Someone", "desc": "Fake identity / impersonation"},
    "ip_violation": {"code": 8, "label": "Intellectual Property", "desc": "Copyright ya trademark violation"},
    "nudity": {"code": 9, "label": "Nudity or Sexual Activity", "desc": "Niyamon ke khilaf sexual content"},
    "self_harm": {"code": 10, "label": "Suicide or Self-Injury", "desc": "Self-harm related content"},
    "illegal_goods": {"code": 11, "label": "Sale of Illegal or Regulated Goods", "desc": "Illegal products ki selling"},
    "something_else": {"code": 12, "label": "Something Else", "desc": "Koi doosri cheez"},
}

# ---------- Global State (thread-safe) ----------
state = {
    "running": False,
    "interval": 10,
    "countdown": 10,
    "elapsed": 0,
    "cycles": 0,
    "mode": "oauth",  # "oauth" | "cookie"
    "oauth_token": None,
    "oauth_user_id": None,
    "cookie_data": {
        "label": "Instagram ID",
        "raw": "",
        "jar": {},
        "user_id": "",
        "updated_at": None,
    },
    "media": [],
    "logs": [],
}
state_lock = threading.RLock()
report_queue = []


def add_log(msg: str):
    now = datetime.now().strftime("%H:%M:%S")
    with state_lock:
        state["logs"].insert(0, {"time": now, "msg": msg})
        if len(state["logs"]) > 100:
            state["logs"].pop()


def parse_cookie_string(raw_cookie: str) -> dict:
    """Convert 'k1=v1; k2=v2' header string into a dict."""
    jar = {}
    for part in raw_cookie.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        jar[k.strip()] = unquote(v.strip())
    return jar


def save_cookie_to_disk():
    with state_lock:
        COOKIE_FILE.write_text(json.dumps(state["cookie_data"], indent=2), encoding="utf-8")


def load_cookie_from_disk():
    if not COOKIE_FILE.exists():
        return
    try:
        saved = json.loads(COOKIE_FILE.read_text(encoding="utf-8"))
        if isinstance(saved, dict):
            raw = saved.get("raw", "")
            jar = saved.get("jar") or parse_cookie_string(raw)
            with state_lock:
                state["cookie_data"].update({
                    "label": saved.get("label") or "Instagram ID",
                    "raw": raw,
                    "jar": jar,
                    "user_id": saved.get("user_id") or jar.get("ds_user_id", ""),
                    "updated_at": saved.get("updated_at"),
                })
    except Exception as e:
        add_log(f"Failed to load cookie file: {e}")


def save_queue_to_disk():
    with state_lock:
        QUEUE_FILE.write_text(json.dumps(report_queue, indent=2), encoding="utf-8")


def load_queue_from_disk():
    if not QUEUE_FILE.exists():
        return
    try:
        items = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
        if isinstance(items, list):
            with state_lock:
                report_queue.clear()
                report_queue.extend(items)
    except Exception as e:
        add_log(f"Failed to load report queue: {e}")


load_cookie_from_disk()
load_queue_from_disk()


def fetch_media_oauth(access_token: str):
    """Fetch recent media using Instagram Graph API."""
    url = f"{GRAPH_URL}/me/media"
    params = {
        "fields": "id,caption,media_type,media_url,permalink,timestamp",
        "access_token": access_token,
        "limit": 20,
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json().get("data", [])


def fetch_media_with_cookie(cookie_jar: dict, user_id: str):
    """Fetch media using a single Instagram account's cookies."""
    if not cookie_jar.get("sessionid"):
        raise ValueError("Cookie me 'sessionid' missing hai.")

    target_uid = user_id or cookie_jar.get("ds_user_id")
    if not target_uid:
        raise ValueError("Cookie me 'ds_user_id' missing hai.")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "X-IG-App-ID": "936619743392459",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.instagram.com/",
    }
    if cookie_jar.get("csrftoken"):
        headers["X-CSRFToken"] = cookie_jar["csrftoken"]

    url = f"https://www.instagram.com/api/v1/feed/user/{target_uid}/"
    resp = requests.get(url, headers=headers, cookies=cookie_jar, timeout=10)
    resp.raise_for_status()
    items = (resp.json().get("items") or [])[:20]
    return [
        {
            "id": item.get("id") or item.get("pk"),
            "caption": (item.get("caption") or {}).get("text", ""),
            "media_type": item.get("media_type"),
            "media_url": (
                (item.get("image_versions2") or {}).get("candidates", [{}])[0].get("url")
            ),
            "permalink": f"https://www.instagram.com/p/{item.get('code')}/" if item.get("code") else "",
            "timestamp": item.get("taken_at"),
        }
        for item in items
    ]


def fetch_current_media_snapshot():
    with state_lock:
        mode = state["mode"]
        oauth_token = state["oauth_token"]
        cookie_jar = dict(state["cookie_data"].get("jar") or {})
        cookie_uid = state["cookie_data"].get("user_id", "")

    if mode == "cookie":
        return fetch_media_with_cookie(cookie_jar, cookie_uid), "cookie"
    if not oauth_token:
        return None, "oauth"
    return fetch_media_oauth(oauth_token), "oauth"


def background_ticker():
    """Background thread: update countdown, cycles, and fetch media."""
    while True:
        time.sleep(1)
        should_fetch = False
        cycle_num = 0

        with state_lock:
            if state["running"]:
                state["elapsed"] += 1
                state["countdown"] -= 1
                if state["countdown"] <= 0:
                    state["cycles"] += 1
                    cycle_num = state["cycles"]
                    state["countdown"] = state["interval"]
                    should_fetch = True

        if should_fetch:
            try:
                media, source = fetch_current_media_snapshot()
                if media is None:
                    add_log("No OAuth access token - skipping fetch")
                else:
                    with state_lock:
                        state["media"] = media
                    add_log(f"Fetched {len(media)} items via {source} (cycle #{cycle_num})")
            except Exception as e:
                add_log(f"API error: {e}")


thread = threading.Thread(target=background_ticker, daemon=True)
thread.start()


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def login():
    params = {
        "client_id": APP_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": "user_profile,user_media",
        "response_type": "code",
    }
    url = f"{AUTH_URL}?{requests.compat.urlencode(params)}"
    return redirect(url)


@app.route("/oauth/callback")
def oauth_callback():
    code = request.args.get("code")
    if not code:
        return "Missing code", 400

    data = {
        "client_id": APP_ID,
        "client_secret": APP_SECRET,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
        "code": code,
    }
    resp = requests.post(TOKEN_URL, data=data, timeout=15)
    if resp.status_code != 200:
        return f"Token exchange failed: {resp.text}", 400

    token_data = resp.json()
    session["access_token"] = token_data["access_token"]
    session["user_id"] = token_data["user_id"]

    with state_lock:
        state["oauth_token"] = token_data["access_token"]
        state["oauth_user_id"] = token_data["user_id"]
        state["mode"] = "oauth"

    add_log(f"Logged in with user ID: {token_data['user_id']}")
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    with state_lock:
        state["oauth_token"] = None
        state["oauth_user_id"] = None
    add_log("Logged out")
    return redirect("/")


# ---------- Single ID Cookie Routes ----------
@app.route("/cookie", methods=["GET"])
def get_cookie():
    with state_lock:
        info = state["cookie_data"]
        jar = info.get("jar") or {}
        return jsonify({
            "mode": state["mode"],
            "label": info["label"],
            "user_id": info.get("user_id") or jar.get("ds_user_id", ""),
            "has_sessionid": bool(jar.get("sessionid")),
            "has_csrftoken": bool(jar.get("csrftoken")),
            "keys": sorted(list(jar.keys())),
            "updated_at": info.get("updated_at"),
        })


@app.route("/cookie", methods=["POST"])
def save_cookie():
    """Save single Instagram ID cookie via raw_cookie string or cookies dict."""
    payload = request.get_json(silent=True) or {}
    raw_cookie = (payload.get("raw_cookie") or "").strip()
    cookie_dict = payload.get("cookies") if isinstance(payload.get("cookies"), dict) else {}

    jar = parse_cookie_string(raw_cookie) if raw_cookie else {}
    for k, v in cookie_dict.items():
        if v is not None and str(v).strip():
            jar[str(k).strip()] = unquote(str(v).strip())

    if not jar.get("sessionid"):
        return jsonify({"error": "sessionid cookie is required"}), 400

    user_id = str(payload.get("user_id") or jar.get("ds_user_id") or "").strip()
    label = (payload.get("label") or "Instagram ID").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with state_lock:
        state["cookie_data"] = {
            "label": label,
            "raw": raw_cookie or "; ".join(f"{k}={v}" for k, v in jar.items()),
            "jar": jar,
            "user_id": user_id,
            "updated_at": now_str,
        }
        if payload.get("use_cookie_mode", True):
            state["mode"] = "cookie"

    save_cookie_to_disk()
    add_log(f"Saved cookie for {label} (uid={user_id or 'unknown'})")
    return jsonify({"status": "saved", "user_id": user_id})


@app.route("/cookie", methods=["DELETE"])
def delete_cookie():
    with state_lock:
        state["cookie_data"] = {
            "label": "Instagram ID",
            "raw": "",
            "jar": {},
            "user_id": "",
            "updated_at": None,
        }
        if state["mode"] == "cookie":
            state["mode"] = "oauth"
    save_cookie_to_disk()
    add_log("Cleared Instagram cookie")
    return jsonify({"status": "deleted"})


# ---------- Report Reasons & Audit Queue Routes ----------
@app.route("/report-reasons", methods=["GET"])
def get_report_reasons():
    return jsonify(REPORT_REASONS)


@app.route("/report-queue", methods=["GET", "POST"])
def manage_report_queue():
    if request.method == "GET":
        with state_lock:
            return jsonify({"count": len(report_queue), "items": list(report_queue)})

    payload = request.get_json(silent=True) or {}
    reason_key = (payload.get("reason") or "").strip().lower()
    target_url = (payload.get("target_url") or "").strip()
    notes = (payload.get("notes") or "").strip()

    if reason_key not in REPORT_REASONS:
        return jsonify({"error": "Invalid reason key", "allowed": list(REPORT_REASONS.keys())}), 400
    if not target_url:
        return jsonify({"error": "target_url is required"}), 400

    with state_lock:
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))
        cookie_uid = state["cookie_data"].get("user_id", "")
        entry = {
            "id": len(report_queue) + 1,
            "target_url": target_url,
            "reason": reason_key,
            "reason_label": REPORT_REASONS[reason_key]["label"],
            "cookie_ready": cookie_ready,
            "actor_user_id": cookie_uid,
            "notes": notes,
            "status": "queued_for_manual_review",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        report_queue.append(entry)

    save_queue_to_disk()
    add_log(f"Queued report ({reason_key}) for {target_url}")
    return jsonify({"status": "queued", "entry": entry}), 201


@app.route("/report-queue/export.csv", methods=["GET"])
def export_report_queue_csv():
    with state_lock:
        rows = list(report_queue)

    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=[
            "id",
            "target_url",
            "reason",
            "reason_label",
            "cookie_ready",
            "actor_user_id",
            "notes",
            "status",
            "created_at",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=report_queue.csv"},
    )


# ---------- Polling & State Routes ----------
@app.route("/state", methods=["GET"])
def get_state():
    with state_lock:
        elapsed_seconds = state["elapsed"]
        hours = elapsed_seconds // 3600
        minutes = (elapsed_seconds % 3600) // 60
        seconds = elapsed_seconds % 60
        elapsed_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        token = session.get("access_token") or state["oauth_token"]
        jar = state["cookie_data"].get("jar") or {}
        cookie_ready = bool(jar.get("sessionid"))

        payload = {
            "running": state["running"],
            "interval": state["interval"],
            "countdown": state["countdown"],
            "elapsed": elapsed_str,
            "cycles": state["cycles"],
            "mode": state["mode"],
            "cookie": {
                "label": state["cookie_data"]["label"],
                "user_id": state["cookie_data"].get("user_id", ""),
                "ready": cookie_ready,
                "updated_at": state["cookie_data"].get("updated_at"),
            },
            "report_queue_count": len(report_queue),
            "media": state["media"],
            "logs": state["logs"][:50],
            "user": {"id": state["oauth_user_id"]} if state["oauth_user_id"] else {},
            "authenticated": bool(token) if state["mode"] == "oauth" else cookie_ready,
        }

    if state["mode"] == "oauth" and token:
        try:
            resp = requests.get(f"{GRAPH_URL}/me", params={"access_token": token}, timeout=5)
            if resp.status_code == 200:
                payload["user"] = resp.json()
        except Exception:
            pass

    return jsonify(payload)


@app.route("/start", methods=["POST"])
def start():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode")

    with state_lock:
        if mode in ("oauth", "cookie"):
            state["mode"] = mode

        active_mode = state["mode"]
        oauth_token = session.get("access_token") or state["oauth_token"]
        if oauth_token:
            state["oauth_token"] = oauth_token
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))

    if active_mode == "oauth" and not oauth_token:
        return jsonify({"error": "Not authenticated via OAuth"}), 401
    if active_mode == "cookie" and not cookie_ready:
        return jsonify({"error": "Instagram cookie is missing"}), 400

    try:
        interval = max(1, int(data.get("interval", 10)))
    except Exception:
        interval = 10

    with state_lock:
        if not state["running"]:
            state["running"] = True
            state["interval"] = interval
            state["countdown"] = interval
            state["elapsed"] = 0
            state["cycles"] = 0
            add_log(f"Started polling ({active_mode})")

    try:
        initial_media, _ = fetch_current_media_snapshot()
        if initial_media is not None:
            with state_lock:
                state["media"] = initial_media
    except Exception as e:
        add_log(f"Initial fetch error: {e}")

    return jsonify({"status": "started", "mode": active_mode})


@app.route("/stop", methods=["POST"])
def stop():
    with state_lock:
        if state["running"]:
            state["running"] = False
            add_log("Stopped polling")
    return jsonify({"status": "stopped"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
