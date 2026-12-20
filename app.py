import os, sys, subprocess, threading, time, signal, secrets
from collections import deque
from functools import wraps
from flask import Flask, request, session, redirect, url_for, jsonify, render_template_string

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
WEB_PASSWORD = os.environ.get("WEB_PASSWORD", "junayed123")
if WEB_PASSWORD == "junayed123":
    print("[SECURITY] Set a strong WEB_PASSWORD environment variable before public deployment.")

process = None
log_buffer = deque(maxlen=400)
proc_lock = threading.Lock()
bot_config = {"uid": "", "password": "", "region": "BD"}
started_at = None

def add_log(line):
    line = line.rstrip()
    if line:
        log_buffer.append({"time": time.strftime("%H:%M:%S"), "message": line[-500:]})

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Authentication required"}), 401
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def read_output(proc):
    try:
        for line in iter(proc.stdout.readline, ""):
            add_log(line)
    except Exception as exc:
        add_log(f"[WEB] Log reader: {exc}")
    finally:
        try: proc.stdout.close()
        except Exception: pass

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        if secrets.compare_digest(request.form.get("password", ""), WEB_PASSWORD):
            session.clear()
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        error = "Incorrect dashboard password"
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def dashboard():
    return render_template_string(DASH_HTML)

@app.route("/api/status")
@login_required
def status():
    global process
    with proc_lock:
        running = process is not None and process.poll() is None
        pid = process.pid if running else None
    return jsonify({"running": running, "pid": pid, "uid": bot_config["uid"], "region": bot_config["region"],
                    "logs": list(log_buffer), "started_at": started_at})

@app.route("/api/start", methods=["POST"])
@login_required
def start_bot():
    global process, started_at, bot_config
    data = request.get_json(silent=True) or {}
    uid = str(data.get("uid", "")).strip()
    password = str(data.get("password", "")).strip()
    region = str(data.get("region", "BD")).strip().upper()
    if not uid.isdigit() or not password:
        return jsonify({"ok": False, "error": "Valid numeric UID and password are required."}), 400
    if region not in ("BD", "IND", "ID", "BR", "US", "SG", "TH", "EU", "ME"):
        return jsonify({"ok": False, "error": "Unsupported region value."}), 400
    with proc_lock:
        if process is not None and process.poll() is None:
            return jsonify({"ok": False, "error": "Bot is already running."}), 409
        bot_config = {"uid": uid, "password": password, "region": region}
        env = os.environ.copy()
        env.update({"BOT_UID": uid, "BOT_PASSWORD": password, "BOT_REGION": region, "PYTHONUNBUFFERED": "1"})
        add_log("[WEB] Starting JUNAYED TCP...")
        try:
            process = subprocess.Popen(
                [sys.executable, "-u", "main.py"], cwd=BASE_DIR, env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                encoding="utf-8", errors="replace", bufsize=1,
                **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True})
            )
            started_at = time.strftime("%Y-%m-%d %H:%M:%S")
            threading.Thread(target=read_output, args=(process,), daemon=True).start()
        except Exception as exc:
            process = None
            add_log(f"[WEB] Start failed: {exc}")
            return jsonify({"ok": False, "error": str(exc)}), 500
    return jsonify({"ok": True, "message": "Bot process started."})

@app.route("/api/stop", methods=["POST"])
@login_required
def stop_bot():
    global process
    with proc_lock:
        if process is None or process.poll() is not None:
            return jsonify({"ok": False, "error": "Bot is not running."}), 400
        try:
            if os.name == "nt":
                process.terminate()
            else:
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            add_log("[WEB] Stop signal sent.")
            return jsonify({"ok": True, "message": "Stop signal sent."})
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

@app.route("/api/clear-logs", methods=["POST"])
@login_required
def clear_logs():
    log_buffer.clear()
    return jsonify({"ok": True})

LOGIN_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>JUNAYED TCP · Login</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 70% 15%,#39202a 0,transparent 38%),radial-gradient(ellipse at 15% 80%,#18222c 0,transparent 40%),#070809;color:#f7f2f4;font-family:Inter,system-ui,Arial;display:grid;place-items:center;padding:20px}.card{width:min(420px,100%);padding:34px;border:1px solid #ffffff24;border-radius:26px;background:linear-gradient(140deg,#ffffff16,#ffffff06);backdrop-filter:blur(24px);box-shadow:0 25px 80px #0009}.brand{text-align:center;letter-spacing:5px;font-size:13px;color:#e5b6c4}.mark{font-size:42px;font-weight:800;letter-spacing:-3px;margin:12px 0}.muted{color:#9b9298;font-size:13px}label{display:block;margin:26px 0 9px;color:#cfc5ca;font-size:12px}input{width:100%;padding:15px;border-radius:13px;border:1px solid #ffffff20;background:#0b0d10;color:white;outline:none}button{margin-top:18px;width:100%;padding:15px;border:0;border-radius:13px;background:linear-gradient(100deg,#d7a2b2,#f1d5dc);color:#171014;font-weight:800;cursor:pointer}.err{color:#ff9aaa;font-size:13px;margin-top:12px}</style></head><body><form class="card" method="post"><div class="brand">JUNAYED TCP</div><div class="mark">Welcome<span style="color:#d7a2b2">.</span></div><div class="muted">Secure access to your control panel.</div><label> DASHBOARD PASSWORD </label><input name="password" type="password" placeholder="Enter dashboard password" required autofocus><button>UNLOCK DASHBOARD ↗</button>{% if error %}<div class="err">{{error}}</div>{% endif %}</form></body></html>"""

DASH_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>JUNAYED TCP · Control</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#08090b;color:#f5f1f3;font-family:Inter,ui-sans-serif,system-ui,Arial;min-height:100vh;background-image:radial-gradient(ellipse at 76% 0%,#542c3b55,transparent 36%),radial-gradient(ellipse at 0% 65%,#17263366,transparent 38%)}.shell{max-width:1200px;margin:auto;padding:24px}.top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 18px;border:1px solid #ffffff1d;background:#ffffff0a;backdrop-filter:blur(22px);border-radius:20px;position:sticky;top:12px;z-index:3}.logo{font-weight:900;letter-spacing:3px}.logo span{color:#dca8b8}.top small{display:block;color:#928a90;letter-spacing:2px;font-size:9px;margin-top:4px}.top form button{background:transparent;border:1px solid #ffffff25;color:#d6cbd0;padding:9px 13px;border-radius:10px;cursor:pointer}.hero{padding:54px 8px 34px;position:relative;overflow:hidden}.eyebrow{color:#d8a4b5;font-size:11px;letter-spacing:4px}.hero h1{font-size:clamp(42px,8vw,82px);letter-spacing:-5px;line-height:.95;margin:15px 0}.hero h1 em{font-style:normal;color:#d9a6b7}.hero p{color:#9e969b;max-width:550px;line-height:1.7}.grid{display:grid;grid-template-columns: minmax(280px, .8fr) minmax(350px,1.2fr);gap:18px}.panel{border:1px solid #ffffff1b;background:linear-gradient(145deg,#ffffff12,#ffffff05);backdrop-filter:blur(24px);border-radius:23px;padding:23px;box-shadow:0 18px 55px #0005}.panel h2{font-size:13px;letter-spacing:2px;margin:0 0 22px;color:#e7dce1}.field{margin-bottom:16px}.field label{display:block;font-size:10px;letter-spacing:2px;color:#a79ca2;margin:0 0 8px}.field input,.field select{width:100%;background:#090b0e;border:1px solid #ffffff20;color:#fff;padding:13px 14px;border-radius:12px;outline:none}.field input:focus,.field select:focus{border-color:#d5a0b1;box-shadow:0 0 0 3px #d5a0b122}.actions{display:flex;gap:10px;margin-top:20px}.btn{border:0;padding:13px 18px;border-radius:12px;font-weight:800;cursor:pointer;transition:.2s}.btn:hover{transform:translateY(-2px);filter:brightness(1.1)}.start{background:linear-gradient(110deg,#d4a0b1,#f1d9e0);color:#160f13;flex:1}.stop{background:#ffffff12;border:1px solid #ffffff25;color:#f1dfe5;flex:1}.statusrow{display:flex;justify-content:space-between;align-items:center;padding-bottom:17px;border-bottom:1px solid #ffffff14}.pill{padding:7px 11px;border-radius:30px;font-size:10px;letter-spacing:1px;background:#ffffff12;color:#bdb4b9}.pill.on{background:#153b2b;color:#8cf0b5}.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor;margin-right:7px}.metrics{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:18px 0}.metric{padding:16px;border-radius:15px;background:#05070975;border:1px solid #ffffff12}.metric small{color:#8f878d;letter-spacing:1px;font-size:9px}.metric strong{display:block;font-size:22px;margin-top:7px}.console{background:#050608;border:1px solid #ffffff13;border-radius:15px;padding:15px;height:340px;overflow:auto;font:12px/1.7 ui-monospace,Consolas,monospace;color:#c9c1c6}.line{border-bottom:1px solid #ffffff08;padding:2px 0;overflow-wrap:anywhere}.line time{color:#bd8fa0;margin-right:10px}.consolehead{display:flex;justify-content:space-between;align-items:center;margin:18px 0 10px}.consolehead small{color:#8d858a;letter-spacing:1px}.clear{background:none;color:#c9a4b1;border:0;cursor:pointer;font-size:11px}.hint{color:#8c848a;font-size:11px;line-height:1.6;margin-top:14px}.toast{position:fixed;bottom:20px;right:20px;background:#252027;border:1px solid #ffffff25;padding:13px 17px;border-radius:12px;display:none;z-index:9}.footer{text-align:center;color:#6e686d;font-size:10px;letter-spacing:2px;padding:30px}@media(max-width:800px){.grid{grid-template-columns:1fr}.hero{padding-top:40px}.hero h1{letter-spacing:-3px}.shell{padding:13px}.top{top:7px}.panel{padding:18px}}</style></head><body><div class="shell"><header class="top"><div class="logo">JUNAYED<span> TCP</span><small>CONTROL CENTER · OB56</small></div><form method="post" action="/logout"><button>LOG OUT ↗</button></form></header><section class="hero"><div class="eyebrow">PREMIUM TCP CONTROL PANEL</div><h1>Take control.<br><em>Stay connected.</em></h1><p>A clean command center for your TCP bot. Configure your own account, launch the engine and monitor its live console.</p></section><main class="grid"><section class="panel"><h2>01 / BOT CONFIGURATION</h2><div class="field"><label>GAME ACCOUNT UID</label><input id="uid" inputmode="numeric" placeholder="Enter your UID" autocomplete="off"></div><div class="field"><label>ACCOUNT PASSWORD / TOKEN VALUE</label><input id="password" type="password" placeholder="Enter your account password" autocomplete="new-password"></div><div class="field"><label>SERVER REGION</label><select id="region"><option>BD</option><option>IND</option><option>ID</option><option>BR</option><option>US</option><option>SG</option><option>TH</option><option>EU</option><option>ME</option></select></div><div class="actions"><button class="btn start" onclick="startBot()">▶ START BOT</button><button class="btn stop" onclick="stopBot()">■ STOP</button></div><p class="hint">Your credentials are passed to the local bot process when you start it. They are not written into the dashboard files. Only use an account you own or are authorized to use.</p></section><section class="panel"><h2>02 / LIVE MONITOR</h2><div class="statusrow"><div><div style="font-size:12px;color:#a69ca2">ENGINE STATUS</div><div style="font-size:22px;font-weight:800;margin-top:6px" id="statusText">Checking...</div></div><span class="pill" id="pill"><i class="dot"></i>OFFLINE</span></div><div class="metrics"><div class="metric"><small>BOT UID</small><strong id="statUid">—</strong></div><div class="metric"><small>REGION</small><strong id="statRegion">—</strong></div></div><div class="consolehead"><small>LIVE TERMINAL OUTPUT</small><button class="clear" onclick="clearLogs()">CLEAR LOGS</button></div><div class="console" id="console"><div class="line">Waiting for bot output...</div></div></section></main><div class="footer">JUNAYED TCP · BUILT FOR CONTROL</div></div><div class="toast" id="toast"></div><script>
const $=id=>document.getElementById(id);let lastLogs=0;
function notify(msg){const t=$('toast');t.textContent=msg;t.style.display='block';setTimeout(()=>t.style.display='none',3000)}
async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}
async function startBot(){try{const d=await api('/api/start',{uid:$('uid').value,password:$('password').value,region:$('region').value});$('password').value='';notify(d.message);refresh()}catch(e){notify(e.message)}}
async function stopBot(){try{const d=await api('/api/stop',{});notify(d.message);refresh()}catch(e){notify(e.message)}}
async function clearLogs(){try{await api('/api/clear-logs',{});refresh()}catch(e){notify(e.message)}}
async function refresh(){try{const d=await api('/api/status');$('statusText').textContent=d.running?'Engine running':'Engine stopped';$('pill').className='pill '+(d.running?'on':'');$('pill').innerHTML='<i class="dot"></i>'+(d.running?'ONLINE':'OFFLINE');$('statUid').textContent=d.uid||'—';$('statRegion').textContent=d.region||'—';const c=$('console');if(d.logs.length!==lastLogs){c.innerHTML=d.logs.map(x=>'<div class="line"><time>'+escapeHtml(x.time)+'</time>'+escapeHtml(x.message)+'</div>').join('')||'<div class="line">Waiting for bot output...</div>';c.scrollTop=c.scrollHeight;lastLogs=d.logs.length}}catch(e){if(e.message.includes('Authentication'))location.href='/login'}}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
refresh();setInterval(refresh,1800);
</script></body></html>"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
