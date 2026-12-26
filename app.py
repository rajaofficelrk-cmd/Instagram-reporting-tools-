import csv
import io
import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, redirect, render_template, request, session

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(24)

# ---------- OAuth Config ----------
APP_ID = os.getenv("INSTAGRAM_APP_ID")
APP_SECRET = os.getenv("INSTAGRAM_APP_SECRET")
REDIRECT_URI = os.getenv("INSTAGRAM_REDIRECT_URI")
AUTH_URL = "https://api.instagram.com/oauth/authorize"
TOKEN_URL = "https://api.instagram.com/oauth/access_token"
GRAPH_URL = "https://graph.instagram.com"

# ---------- Persistence Paths (Render-safe default in /tmp if not set) ----------
DEFAULT_DIR = Path("/tmp") if Path("/tmp").exists() else Path(".")
COOKIE_FILE = Path(os.getenv("IG_COOKIE_FILE", str(DEFAULT_DIR / "ig_cookie.json")))
QUEUE_FILE = Path(os.getenv("IG_REPORT_QUEUE_FILE", str(DEFAULT_DIR / "report_queue.json")))

# ---------- Timer Config ----------
FIXED_INTERVAL = int(os.getenv("IG_FIXED_INTERVAL", "5"))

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
    "something_else": {"code": 12, "label": "Something Else", "desc": "Koi doosri genuine violation"},
}

state = {
    "running": False,
    "interval": FIXED_INTERVAL,
    "countdown": FIXED_INTERVAL,
    "elapsed": 0,
    "cycles": 0,
    "mode": "queue_only",  # "queue_only" | "cookie_fetch" | "oauth"
    "oauth_token": None,
    "oauth_user_id": None,
    "cookie_data": {
        "label": "Instagram ID",
        "raw": "",
        "jar": {},
        "user_id": "",
        "updated_at": None,
    },
    "target": {
        "raw": "",
        "username": "",
        "user_id": "",
        "content_type": "profile",
        "shortcode": "",
        "reasons": ["spam"],
        "notes": "",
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
    jar = {}
    for part in raw_cookie.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        jar[k.strip()] = unquote(v.strip())
    return jar


def normalize_reasons(raw_reasons) -> list[str]:
    if isinstance(raw_reasons, str):
        candidates = [r.strip().lower() for r in raw_reasons.split(",") if r.strip()]
    elif isinstance(raw_reasons, (list, tuple, set)):
        candidates = [str(r).strip().lower() for r in raw_reasons if str(r).strip()]
    else:
        candidates = []

    valid = []
    for r in candidates:
        if r in REPORT_REASONS and r not in valid:
            valid.append(r)
    return valid


def parse_target_input(raw_target: str) -> dict:
    raw = (raw_target or "").strip()
    user_id = ""
    username = ""
    content_type = "profile"
    shortcode = ""

    if raw.isdigit():
        user_id = raw
        content_type = "user_id"
    elif raw:
        if "://" in raw:
            parsed = urlparse(raw)
            parts = [p for p in parsed.path.strip("/").split("/") if p]
            if parts:
                if parts[0] in ("p", "reel", "reels", "tv"):
                    content_type = "reel" if parts[0].startswith("reel") else parts[0]
                    shortcode = parts[1] if len(parts) > 1 else ""
                elif parts[0] == "stories" and len(parts) > 1:
                    content_type = "story"
                    username = parts[1].lstrip("@")
                else:
                    username = parts[0].lstrip("@")
        else:
            cleaned = raw.lstrip("@").strip("/")
            if cleaned.isdigit():
                user_id = cleaned
                content_type = "user_id"
            else:
                username = re.sub(r"[^A-Za-z0-9._]", "", cleaned)

    return {
        "raw": raw,
        "username": username,
        "user_id": user_id,
        "content_type": content_type,
        "shortcode": shortcode,
    }


def save_cookie_to_disk():
    with state_lock:
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)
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
        QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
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
    url = f"{GRAPH_URL}/me/media"
    params = {
        "fields": "id,caption,media_type,media_url,permalink,timestamp",
        "access_token": access_token,
        "limit": 20,
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json().get("data", [])


def fetch_media_with_cookie(cookie_jar: dict, fallback_uid: str, target_uid: str):
    if not cookie_jar.get("sessionid"):
        raise ValueError("Cookie me 'sessionid' missing hai.")

    uid = target_uid or fallback_uid or cookie_jar.get("ds_user_id")
    if not uid:
        raise ValueError("Target User ID ya ds_user_id missing hai.")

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

    url = f"https://www.instagram.com/api/v1/feed/user/{uid}/"
    resp = requests.get(url, headers=headers, cookies=cookie_jar, timeout=10)
    resp.raise_for_status()
    items = (resp.json().get("items") or [])[:20]
    return [
        {
            "id": item.get("id") or item.get("pk"),
            "caption": (item.get("caption") or {}).get("text", ""),
            "media_type": item.get("media_type"),
            "media_url": ((item.get("image_versions2") or {}).get("candidates", [{}])[0].get("url")),
            "permalink": f"https://www.instagram.com/p/{item.get('code')}/" if item.get("code") else "",
            "timestamp": item.get("taken_at"),
        }
        for item in items
    ]


def record_target_audit_entry(cycle_num: int):
    with state_lock:
        target = dict(state["target"])
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))
        cookie_uid = state["cookie_data"].get("user_id", "")
        reasons = normalize_reasons(target.get("reasons"))
        if not reasons:
            reasons = ["something_else"]

        target_label = target.get("raw") or target.get("user_id") or target.get("username")
        if not target_label:
            return None

        entry = {
            "id": len(report_queue) + 1,
            "target_url": target_label,
            "content_type": target.get("content_type", "profile"),
            "shortcode": target.get("shortcode", ""),
            "target_username": target.get("username", ""),
            "target_user_id": target.get("user_id", ""),
            "reasons": reasons,
            "reason_labels": [REPORT_REASONS[r]["label"] for r in reasons],
            "cookie_ready": cookie_ready,
            "actor_user_id": cookie_uid,
            "notes": target.get("notes", ""),
            "cycle": cycle_num,
            "status": "queued_local_only",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        report_queue.append(entry)

    save_queue_to_disk()
    return entry


def background_ticker():
    while True:
        time.sleep(1)
        should_run = False
        cycle_num = 0

        with state_lock:
            if state["running"]:
                state["elapsed"] += 1
                state["countdown"] -= 1
                if state["countdown"] <= 0:
                    state["cycles"] += 1
                    cycle_num = state["cycles"]
                    state["countdown"] = state["interval"]
                    should_run = True

        if should_run:
            entry = record_target_audit_entry(cycle_num)
            if entry:
                add_log(
                    f"Audit queued ({', '.join(entry['reasons'])}) for {entry['target_url']} [cycle #{cycle_num}]"
                )

            try:
                with state_lock:
                    mode = state["mode"]
                    oauth_token = state["oauth_token"]
                    jar = dict(state["cookie_data"].get("jar") or {})
                    cookie_uid = state["cookie_data"].get("user_id", "")
                    target_uid = state["target"].get("user_id", "")

                if mode == "cookie_fetch" and target_uid:
                    media = fetch_media_with_cookie(jar, cookie_uid, target_uid)
                elif mode == "oauth" and oauth_token:
                    media = fetch_media_oauth(oauth_token)
                else:
                    media = None

                if media is not None:
                    with state_lock:
                        state["media"] = media
                    add_log(f"Fetched {len(media)} items (cycle #{cycle_num})")
            except Exception as e:
                add_log(f"Fetch error: {e}")


thread = threading.Thread(target=background_ticker, daemon=True)
thread.start()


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
    return redirect(f"{AUTH_URL}?{requests.compat.urlencode(params)}")


@app.route("/oauth/callback")
def oauth_callback():
    code = request.args.get("code")
    if not code:
        return "Missing code", 400
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": APP_ID,
            "client_secret": APP_SECRET,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "code": code,
        },
        timeout=15,
    )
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
        if state["mode"] == "oauth":
            state["mode"] = "queue_only"
    add_log("Logged out")
    return redirect("/")


@app.route("/cookie", methods=["GET", "POST", "DELETE"])
def cookie_route():
    if request.method == "GET":
        with state_lock:
            info = state["cookie_data"]
            jar = info.get("jar") or {}
            return jsonify({
                "mode": state["mode"],
                "label": info["label"],
                "user_id": info.get("user_id") or jar.get("ds_user_id", ""),
                "has_sessionid": bool(jar.get("sessionid")),
                "updated_at": info.get("updated_at"),
            })

    if request.method == "DELETE":
        with state_lock:
            state["cookie_data"] = {"label": "Instagram ID", "raw": "", "jar": {}, "user_id": "", "updated_at": None}
            if state["mode"] == "cookie_fetch":
                state["mode"] = "queue_only"
        save_cookie_to_disk()
        add_log("Cleared Instagram cookie")
        return jsonify({"status": "deleted"})

    payload = request.get_json(silent=True) or {}
    raw_cookie = (payload.get("raw_cookie") or "").strip()
    jar = parse_cookie_string(raw_cookie) if raw_cookie else {}
    if not jar.get("sessionid"):
        return jsonify({"error": "sessionid cookie is required"}), 400

    user_id = str(payload.get("user_id") or jar.get("ds_user_id") or "").strip()
    label = (payload.get("label") or "Instagram ID").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with state_lock:
        state["cookie_data"] = {
            "label": label,
            "raw": raw_cookie,
            "jar": jar,
            "user_id": user_id,
            "updated_at": now_str,
        }

    save_cookie_to_disk()
    add_log(f"Saved single ID cookie ({label}, uid={user_id or 'unknown'})")
    return jsonify({"status": "saved", "user_id": user_id})


@app.route("/target", methods=["GET", "POST"])
def target_route():
    if request.method == "GET":
        with state_lock:
            return jsonify(state["target"])

    payload = request.get_json(silent=True) or {}
    raw_target = (payload.get("target") or payload.get("target_url") or "").strip()
    raw_reasons = payload.get("reasons") if "reasons" in payload else payload.get("reason")
    reasons = normalize_reasons(raw_reasons)
    notes = (payload.get("notes") or "").strip()

    if not raw_target:
        return jsonify({"error": "Instagram user ID ya link required hai"}), 400
    if not reasons:
        return jsonify({"error": "Kam se kam 1 valid reason select karein", "allowed": list(REPORT_REASONS.keys())}), 400

    parsed = parse_target_input(raw_target)
    with state_lock:
        state["target"] = {
            **parsed,
            "reasons": reasons,
            "notes": notes,
        }

    add_log(f"Target set: {raw_target} (reasons={', '.join(reasons)})")
    return jsonify({"status": "saved", "target": state["target"]})


@app.route("/report-reasons", methods=["GET"])
def get_report_reasons():
    return jsonify(REPORT_REASONS)


@app.route("/report-queue", methods=["GET", "POST"])
def manage_report_queue():
    if request.method == "GET":
        with state_lock:
            return jsonify({"count": len(report_queue), "items": list(report_queue)})

    payload = request.get_json(silent=True) or {}
    raw_reasons = payload.get("reasons") if "reasons" in payload else payload.get("reason")
    reasons = normalize_reasons(raw_reasons)
    target_url = (payload.get("target_url") or "").strip()
    notes = (payload.get("notes") or "").strip()

    if not reasons:
        return jsonify({"error": "Invalid reason key", "allowed": list(REPORT_REASONS.keys())}), 400
    if not target_url:
        return jsonify({"error": "target_url is required"}), 400

    parsed = parse_target_input(target_url)
    with state_lock:
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))
        cookie_uid = state["cookie_data"].get("user_id", "")
        entry = {
            "id": len(report_queue) + 1,
            "target_url": target_url,
            "content_type": parsed["content_type"],
            "shortcode": parsed["shortcode"],
            "target_username": parsed["username"],
            "target_user_id": parsed["user_id"],
            "reasons": reasons,
            "reason_labels": [REPORT_REASONS[r]["label"] for r in reasons],
            "cookie_ready": cookie_ready,
            "actor_user_id": cookie_uid,
            "notes": notes,
            "cycle": state["cycles"],
            "status": "queued_local_only",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        report_queue.append(entry)

    save_queue_to_disk()
    add_log(f"Queued report ({', '.join(reasons)}) for {target_url}")
    return jsonify({"status": "queued", "entry": entry}), 201


@app.route("/report-queue/export.csv", methods=["GET"])
def export_report_queue_csv():
    with state_lock:
        rows = [
            {
                **r,
                "reasons": ", ".join(r.get("reasons") or []),
                "reason_labels": ", ".join(r.get("reason_labels") or []),
            }
            for r in report_queue
        ]
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=[
            "id", "target_url", "content_type", "shortcode", "target_username",
            "target_user_id", "reasons", "reason_labels", "cookie_ready",
            "actor_user_id", "notes", "cycle", "status", "created_at",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=report_queue.csv"},
    )


@app.route("/state", methods=["GET"])
def get_state():
    with state_lock:
        elapsed = state["elapsed"]
        elapsed_str = f"{elapsed // 3600:02d}:{(elapsed % 3600) // 60:02d}:{elapsed % 60:02d}"
        jar = state["cookie_data"].get("jar") or {}
        cookie_ready = bool(jar.get("sessionid"))
        token = session.get("access_token") or state["oauth_token"]

        return jsonify({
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
            "target": dict(state["target"]),
            "report_queue_count": len(report_queue),
            "media": state["media"],
            "logs": state["logs"][:50],
            "authenticated": cookie_ready if state["mode"] == "cookie_fetch" else bool(token),
        })


@app.route("/start", methods=["POST"])
def start():
    data = request.get_json(silent=True) or {}
    mode = (data.get("mode") or "queue_only").strip().lower()
    if mode not in ("queue_only", "cookie_fetch", "oauth"):
        mode = "queue_only"

    raw_cookie = (data.get("raw_cookie") or "").strip()
    raw_target = (data.get("target") or "").strip()
    raw_reasons = data.get("reasons") if "reasons" in data else data.get("reason")
    reasons = normalize_reasons(raw_reasons)

    if raw_cookie:
        jar = parse_cookie_string(raw_cookie)
        if not jar.get("sessionid"):
            return jsonify({"error": "Cookie me sessionid zaroori hai"}), 400
        with state_lock:
            state["cookie_data"] = {
                "label": (data.get("label") or "Instagram ID").strip(),
                "raw": raw_cookie,
                "jar": jar,
                "user_id": str(data.get("cookie_user_id") or jar.get("ds_user_id") or "").strip(),
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        save_cookie_to_disk()

    if raw_target or reasons:
        with state_lock:
            current_target = raw_target or state["target"].get("raw", "")
            current_reasons = reasons or normalize_reasons(state["target"].get("reasons")) or ["spam"]
            if not current_target:
                return jsonify({"error": "Target Instagram user ID ya link zaroori hai"}), 400
            parsed = parse_target_input(current_target)
            state["target"] = {
                **parsed,
                "reasons": current_reasons,
                "notes": (data.get("notes") or state["target"].get("notes") or "").strip(),
            }

    with state_lock:
        cookie_ready = bool((state["cookie_data"].get("jar") or {}).get("sessionid"))
        target_ready = bool(state["target"].get("raw"))
        oauth_token = session.get("access_token") or state["oauth_token"]

    if mode == "cookie_fetch" and not cookie_ready:
        return jsonify({"error": "Pehle single ID cookie dalein"}), 400
    if mode == "oauth" and not oauth_token:
        return jsonify({"error": "OAuth login missing"}), 401
    if not target_ready:
        return jsonify({"error": "Pehle Instagram user ID ya link dalein"}), 400

    try:
        interval = max(1, int(data.get("interval", FIXED_INTERVAL)))
    except Exception:
        interval = FIXED_INTERVAL

    with state_lock:
        state["running"] = True
        state["mode"] = mode
        state["interval"] = interval
        state["countdown"] = interval
        state["elapsed"] = 0
        state["cycles"] = 0

    entry = record_target_audit_entry(0)
    add_log(
        f"Started ({mode}) for {state['target']['raw']} [reasons={', '.join(state['target']['reasons'])}]"
    )
    return jsonify({"status": "started", "mode": mode, "queued": entry})


@app.route("/stop", methods=["POST"])
def stop():
    with state_lock:
        state["running"] = False
    add_log("Stopped")
    return jsonify({"status": "stopped"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
