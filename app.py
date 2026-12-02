import os
import time
import uuid
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
import automation

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "james-xyz-change-me")
PASSWORD = os.environ.get("PANEL_PASSWORD", "jamesabbu")

DEFAULT_ATTACK_TEMPLATE = (
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
    "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>"
)
DEFAULT_NAME_TEMPLATE = "{target} say James abbu {heart}"

tasks = {}
main_state_path = "ig_state.json"


def log_to_task(task_id, msg):
    if task_id in tasks:
        tasks[task_id]["logs"].append(msg)
        if len(tasks[task_id]["logs"]) > 60:
            tasks[task_id]["logs"] = tasks[task_id]["logs"][-60:]


def _require_auth():
    return bool(session.get("logged_in"))


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password", "") == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("panel"))
        return render_template("login.html", error="❌ Wrong password")
    return render_template("login.html")


@app.route("/panel")
def panel():
    if not _require_auth():
        return redirect(url_for("login"))
    return render_template("panel.html")


@app.route("/api/session-status")
def session_status():
    if not _require_auth():
        return jsonify({"ok": False})
    return jsonify(
        {
            "ok": True,
            "has_session": os.path.exists(main_state_path),
            "default_attack_template": DEFAULT_ATTACK_TEMPLATE,
            "default_name_template": DEFAULT_NAME_TEMPLATE,
            "default_dm_selector": automation.DM_SELECTORS[0],
            "default_info_selector": automation.INFO_BTN_SELECTORS[0],
            "default_name_input_selector": automation.NAME_INPUT_SELECTORS[0],
        }
    )


@app.route("/api/save-id", methods=["POST"])
def save_id():
    if not _require_auth():
        return jsonify({"ok": False})
    data = request.get_json(silent=True) or {}
    sid = data.get("sessionid", "").strip()
    if not sid:
        return jsonify({"ok": False, "msg": "❌ Session ID खाली है!"})

    temp_auto = automation.IGAutomation(lambda x, y: None, main_state_path, "Main")
    ok, msg = temp_auto.save_sessionid(sid)
    if ok:
        return jsonify({"ok": True, "msg": "✅ Session ID Saved!"})
    return jsonify({"ok": False, "msg": f"❌ {msg}"})


@app.route("/api/add-task", methods=["POST"])
def add_task():
    if not _require_auth():
        return jsonify({"ok": False})
    if not os.path.exists(main_state_path):
        return jsonify({"ok": False, "msg": "पहले Session ID सेव करें!"})

    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"ok": False, "msg": "❌ Group URL खाली है!"})
    if not url.startswith("http"):
        url = f"https://www.instagram.com/direct/t/{url.strip('/')}/"

    task_id = str(uuid.uuid4())[:6]
    auto = automation.IGAutomation(lambda tid, m: log_to_task(tid, m), main_state_path, task_id)
    tasks[task_id] = {
        "id": task_id,
        "url": url,
        "auto": auto,
        "logs": [f"[{time.strftime('%H:%M:%S')}] ✅ Task Created"],
    }
    return jsonify({"ok": True, "msg": "Task Added!"})


@app.route("/api/tasks")
def get_tasks():
    if not _require_auth():
        return jsonify({"ok": False})
    res = []
    for tid, data in tasks.items():
        a = data["auto"]
        res.append(
            {
                "id": tid,
                "url": data["url"],
                "attack": a.attack_running,
                "namechange": a.namechange_running,
                "sent_count": a.sent_count,
                "name_count": a.name_count,
                "logs": data["logs"][-25:],
            }
        )
    return jsonify({"ok": True, "tasks": res})


@app.route("/api/task/<tid>/start-attack", methods=["POST"])
def start_task_attack(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False, "msg": "Task not found"})
    data = request.get_json(silent=True) or {}
    target = data.get("target", "").strip()
    template = data.get("template", "").strip() or DEFAULT_ATTACK_TEMPLATE
    dm_selector = data.get("dm_selector", "").strip() or None

    if "{target}" in template and not target:
        return jsonify({"ok": False, "msg": "❌ Target Name खाली है!"})

    try:
        delay = max(0.1, float(data.get("delay", 0.5)))
    except (TypeError, ValueError):
        delay = 0.5

    ok, msg = tasks[tid]["auto"].start_attack(
        tasks[tid]["url"], template, target, delay=delay, custom_dm_selector=dm_selector
    )
    if ok:
        log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🔥 Attack Started ({delay}s delay)")
    return jsonify({"ok": ok, "msg": msg})


@app.route("/api/task/<tid>/start-name", methods=["POST"])
def start_task_name(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False, "msg": "Task not found"})
    data = request.get_json(silent=True) or {}
    target = data.get("target", "").strip()
    template = data.get("template", "").strip() or DEFAULT_NAME_TEMPLATE
    info_selector = data.get("info_selector", "").strip() or None
    name_input_selector = data.get("name_input_selector", "").strip() or None

    if "{target}" in template and not target:
        return jsonify({"ok": False, "msg": "❌ Target Name खाली है!"})

    try:
        interval = max(3.0, float(data.get("interval", 15)))
    except (TypeError, ValueError):
        interval = 15.0

    ok, msg = tasks[tid]["auto"].start_namechange(
        tasks[tid]["url"],
        template,
        target,
        interval=interval,
        custom_info_selector=info_selector,
        custom_input_selector=name_input_selector,
    )
    if ok:
        log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] ✏️ Name Changer Started ({interval}s)")
    return jsonify({"ok": ok, "msg": msg})


@app.route("/api/task/<tid>/stop-attack", methods=["POST"])
def stop_task_attack(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False})
    tasks[tid]["auto"].stop_attack()
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🛑 Attack Stopped")
    return jsonify({"ok": True, "msg": "Attack Stopped!"})


@app.route("/api/task/<tid>/stop-name", methods=["POST"])
def stop_task_name(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False})
    tasks[tid]["auto"].stop_namechange()
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🛑 Name Changer Stopped")
    return jsonify({"ok": True, "msg": "Name Changer Stopped!"})


@app.route("/api/task/<tid>/stop", methods=["POST"])
def stop_task(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False})
    tasks[tid]["auto"].stop_all()
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🛑 All Stopped")
    return jsonify({"ok": True, "msg": "Stopped!"})


@app.route("/api/task/<tid>/clear-logs", methods=["POST"])
def clear_task_logs(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False})
    tasks[tid]["logs"] = []
    tasks[tid]["auto"].logs = []
    return jsonify({"ok": True})


@app.route("/api/task/<tid>/delete", methods=["POST"])
def delete_task(tid):
    if not _require_auth() or tid not in tasks:
        return jsonify({"ok": False})
    tasks[tid]["auto"].stop_all()
    del tasks[tid]
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 80))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
