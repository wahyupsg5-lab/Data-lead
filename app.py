"""
Railway service: tarik historis (funding/OI/LSR) + kumpulkan order-flow/likuidasi live.
Buka URL service -> tekan "Tarik historis" -> unduh "ZIP semua" -> kirim ke Claude.
Collector live jalan otomatis di background sejak boot.
"""
import os
import io
import zipfile
import threading
from flask import Flask, jsonify, send_file, render_template_string, abort

import fetcher
import collector

DATA_DIR = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") or os.environ.get("DATA_DIR", "data")
LEAD_DIR = os.path.join(DATA_DIR, "leading_data")
FLOW_DIR = os.path.join(DATA_DIR, "flow_data")
for d in (LEAD_DIR, FLOW_DIR):
    os.makedirs(d, exist_ok=True)

app = Flask(__name__)
fetch_status = {"running": False, "done": False, "log": []}

# collector live mulai saat boot (semua koin; order-flow semua koin = bandwidth besar)
try:
    _live_coins = fetcher.all_symbols()
except Exception as e:
    print("all_symbols gagal saat boot:", e, flush=True); _live_coins = []
collector.start_collector(FLOW_DIR, _live_coins)

def _run_fetch():
    fetch_status.update(running=True, done=False, log=[])
    try:
        fetcher.fetch_all(LEAD_DIR, lambda m: fetch_status["log"].append(m))
        fetch_status["done"] = True
    except Exception as e:
        fetch_status["log"].append("ERROR: %s" % e)
    finally:
        fetch_status["running"] = False

def _files():
    out = []
    for base, sub in ((LEAD_DIR, "leading_data"), (FLOW_DIR, "flow_data")):
        for f in sorted(os.listdir(base)):
            p = os.path.join(base, f)
            out.append(dict(folder=sub, name=f, size=os.path.getsize(p)))
    return out

@app.route("/fetch")
def fetch():
    if not fetch_status["running"]:
        threading.Thread(target=_run_fetch, daemon=True).start()
    return jsonify(started=True)

@app.route("/status")
def status():
    return jsonify(fetch_status)

@app.route("/files")
def files():
    return jsonify(_files())

@app.route("/download/<folder>/<name>")
def download(folder, name):
    base = LEAD_DIR if folder == "leading_data" else FLOW_DIR
    p = os.path.join(base, os.path.basename(name))
    if not os.path.isfile(p):
        abort(404)
    return send_file(p, as_attachment=True)

@app.route("/zipall")
def zipall():
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
        for base, sub in ((LEAD_DIR, "leading_data"), (FLOW_DIR, "flow_data")):
            for f in os.listdir(base):
                z.write(os.path.join(base, f), arcname=f"{sub}/{f}")
    mem.seek(0)
    return send_file(mem, as_attachment=True, download_name="leading_data_all.zip",
                     mimetype="application/zip")

@app.route("/health")
def health():
    return "ok"

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Leading Data Lab</title>
<style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 14px;background:#0f1115;color:#e6e6e6}
h1{font-size:20px} .card{background:#181b22;border:1px solid #2a2f3a;border-radius:10px;padding:14px;margin:12px 0}
button{background:#3b82f6;border:0;color:#fff;padding:10px 16px;border-radius:8px;font-size:15px}
a{color:#7db1ff} table{width:100%;border-collapse:collapse;font-size:13px}
td,th{text-align:left;padding:4px 6px;border-bottom:1px solid #232733}
.small{color:#8b93a7;font-size:12px} pre{white-space:pre-wrap;font-size:12px;color:#9fe0a0}
</style></head><body>
<h1>Leading Data Lab</h1>
<p class=small>Koin: {{coins|length}} linear USDT perp (otomatis dari Bybit)</p>
<div class=card>
  <b>1. Historis SEMUA koin (funding / OI / kline 1h)</b><br>
  <p class=small>36 coin backtest, level 1 jam (funding/OI/kline_1h). 5m menyusul untuk yang lolos.
  5m x ratusan koin = GB & berjam-jam). Proses bisa 2-4 jam; biarkan jalan di background.</p>
  <button onclick="doFetch()">Tarik historis</button>
  <pre id=log></pre>
</div>
<div class=card>
  <b>2. Live (order-flow + likuidasi)</b><br>
  <p class=small>Berjalan otomatis di background sejak service hidup. Biarkan beberapa hari/minggu agar terkumpul.</p>
</div>
<div class=card>
  <b>3. Unduh untuk dikirim ke Claude</b><br>
  <p><a href="/zipall">⬇️ ZIP semua CSV</a></p>
  <table><thead><tr><th>folder</th><th>file</th><th>KB</th></tr></thead><tbody>
  {% for f in files %}<tr><td>{{f.folder}}</td>
  <td><a href="/download/{{f.folder}}/{{f.name}}">{{f.name}}</a></td>
  <td>{{ '%.1f'|format(f.size/1024) }}</td></tr>{% endfor %}
  </tbody></table>
</div>
<script>
async function doFetch(){
  await fetch('/fetch');
  const poll=setInterval(async()=>{
    const s=await (await fetch('/status')).json();
    document.getElementById('log').textContent=s.log.join('\\n');
    if(!s.running && s.done){clearInterval(poll); setTimeout(()=>location.reload(),800);}
  },1500);
}
</script>
</body></html>"""

@app.route("/")
def home():
    return render_template_string(PAGE, coins=_live_coins, files=_files())

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
