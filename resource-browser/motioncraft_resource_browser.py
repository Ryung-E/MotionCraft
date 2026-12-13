#!/usr/bin/env python3
"""MotionCraft read-only browser for a local oneM2M Mobius instance.
Run: python3 motioncraft_resource_browser.py
Then open http://127.0.0.1:8765 in Safari.
No external Python dependencies. Does not modify Mobius or Minecraft.
"""
import json
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

HOST = "127.0.0.1"
PORT = int(os.environ.get("MOTIONCRAFT_BROWSER_PORT", "8765"))
MOBIUS = os.environ.get("MOTIONCRAFT_MOBIUS_URL", "http://127.0.0.1:7579").rstrip("/")
PATHS = {
    "ae": "/Mobius/SOPHIE_DEMO",
    "container": "/Mobius/SOPHIE_DEMO/magic",
    "latest": "/Mobius/SOPHIE_DEMO/magic/la",
}

HTML = r'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MotionCraft | Mobius Resource Browser</title>
<style>
:root{color-scheme:dark;font-family:ui-sans-serif,system-ui,-apple-system,'Apple SD Gothic Neo',sans-serif;background:#0d121b;color:#e8eef7}
*{box-sizing:border-box}body{margin:0;padding:20px;min-width:650px}.wrap{max-width:1160px;margin:auto}
header{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #293447;padding-bottom:18px;margin-bottom:20px}
h1{font-size:26px;margin:0 0 5px}.sub{color:#9daaba;font-size:13px} .status{display:flex;align-items:center;gap:8px;font-weight:700;font-size:14px}
.dot{width:10px;height:10px;border-radius:50%;background:#8d99a9}.dot.ok{background:#38c894;box-shadow:0 0 9px #38c89470}.dot.bad{background:#ff7581}
.layout{display:grid;grid-template-columns:minmax(220px,1fr) minmax(400px,2fr);gap:15px}
.card{background:#151d29;border:1px solid #2c394a;border-radius:13px;padding:20px;margin-bottom:15px}
.hd{font-size:13px;text-transform:uppercase;letter-spacing:1px;color:#a8b7c8;margin-bottom:14px;font-weight:700}
.tree{line-height:2.5;font-size:15px}.indent1{padding-left:18px}.indent2{padding-left:38px}.indent3{padding-left:58px}
.node{font-weight:700}.type{font-size:11px;color:#7fc0ef;margin-left:7px}.val{font-size:28px;font-weight:800;overflow-wrap:anywhere;margin:8px 0}
.hint{font-size:12px;color:#a2afbf}.kv{display:grid;grid-template-columns:115px minmax(0,1fr);gap:9px;padding:9px 0;border-bottom:1px solid #293342;font-size:13px}
.kv code{overflow-wrap:anywhere}.key{color:#9aabbe}.pill{display:inline-block;padding:4px 11px;border-radius:20px;background:#28394f;color:#a9defe;font-size:12px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b111b;color:#c5e3fd;border:1px solid #29394b;padding:14px;border-radius:9px;font-size:12px;max-height:370px;overflow:auto}
.error{color:#ffb6bf}.success{color:#58dab0}.foot{font-size:12px;color:#8d9aaa;margin-top:10px}button{background:#273b55;color:#fff;border:1px solid #4b6385;padding:9px 14px;border-radius:8px;cursor:pointer}
@media(max-width:820px){.layout{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<header><div><h1>MotionCraft <span style="color:#91d5ff">/ Resource Browser</span></h1><div class="sub">oneM2M · Mobius · SOPHIE_DEMO / magic · 읽기 전용 실시간 조회</div></div><div class="status"><span id="dot" class="dot"></span><span id="status">연결 확인 중</span></div></header>
<div class="layout"><div><div class="card"><div class="hd">Resource hierarchy</div>
<div class="tree"><div class="node">▣ Mobius <span class="type">CSE</span></div><div class="indent1">▸ SOPHIE_DEMO <span class="type">AE</span> <span id="aeStatus"></span></div><div class="indent2">▸ magic <span class="type">CNT</span> <span id="cntStatus"></span></div><div class="indent3">◆ latest <span class="type">CIN</span> <span id="cinStatus"></span></div></div></div>
<div class="card"><div class="hd">Polling / Information</div><div class="hint">Mobius에 요청하는 GET API</div><div class="hint" style="margin-top:9px;overflow-wrap:anywhere">/Mobius/SOPHIE_DEMO/magic/la</div><p><span class="pill">1.5초 간격 새로고침</span></p><button id="refresh">지금 새로고침</button><div class="foot">공식 oneM2M Browser가 아닌, MotionCraft 시연용 읽기 전용 뷰어입니다.</div></div></div>
<div><div class="card"><div class="hd">Latest received command</div><div id="command" class="val">—</div><div id="received" class="hint">명령을 기다리는 중입니다.</div><div class="kv"><span class="key">Resource ID (ri)</span><code id="ri">—</code></div><div class="kv"><span class="key">Created (ct)</span><code id="ct">—</code></div><div class="kv"><span class="key">Container</span><code>magic</code></div><div id="error" class="error" style="padding-top:12px"></div></div>
<div class="card"><div class="hd">Actual Mobius JSON · m2m:cin</div><pre id="raw">연결 중...</pre></div></div></div>
<div class="foot" id="updated">—</div>
</div><script>
const $ = (id)=>document.getElementById(id);
async function refresh(){try{const resp=await fetch('/api/resource',{cache:'no-store'});const data=await resp.json();
const ok=data.latest&&data.latest.ok;
$('dot').className='dot '+(ok?'ok':'bad');$('status').textContent=ok?'Mobius 연결됨':'조회 실패';
for(const [id,key] of [['aeStatus','ae'],['cntStatus','container'],['cinStatus','latest']]){$(id).textContent=(data[key]&&data[key].ok)?'✓':'×';$(id).className=(data[key]&&data[key].ok)?'success':'error'}
const cin=ok?((data.latest.data||{})['m2m:cin']||{}):{};
$('command').textContent=cin.con===undefined?'—':typeof cin.con==='string'?cin.con:JSON.stringify(cin.con);
$('ri').textContent=cin.ri||'—';$('ct').textContent=cin.ct||'—';
$('received').textContent=ok?'Mobius에서 조회한 최신 ContentInstance':'Mobius와 연결되어 있는지 확인하세요';
$('error').textContent=ok?'':(data.latest&&data.latest.error||'최신 명령을 읽을 수 없습니다.');
$('raw').textContent=ok?JSON.stringify(data.latest.data,null,2):JSON.stringify(data.latest,null,2);
$('updated').textContent='브라우저 조회 시간: '+new Date().toLocaleString('ko-KR');
}catch(err){$('dot').className='dot bad';$('status').textContent='연결 실패';$('error').textContent=String(err)}}
$('refresh').addEventListener('click',refresh);refresh();setInterval(refresh,1500);
</script></body></html>'''


def mobius_read(path):
    request = Request(MOBIUS + path, headers={
        "X-M2M-RI": "motioncraft-view-" + uuid.uuid4().hex,
        "X-M2M-Origin": "SOrigin",
        "Accept": "application/json",
    }, method="GET")
    try:
        with urlopen(request, timeout=2.5) as response:
            payload = response.read(1_000_000)
            return {"ok": True, "http_status": response.status, "data": json.loads(payload.decode("utf-8"))}
    except HTTPError as exc:
        return {"ok": False, "http_status": exc.code, "error": f"Mobius HTTP {exc.code}"}
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        return {"ok": False, "error": str(exc)}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            body = HTML.encode("utf-8")
            content_type = "text/html; charset=utf-8"
        elif self.path == "/api/resource":
            state = {name: mobius_read(path) for name, path in PATHS.items()}
            body = json.dumps(state, ensure_ascii=False).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        if self.path != "/api/resource":
            super().log_message(format, *args)


if __name__ == "__main__":
    print("MotionCraft Resource Browser", flush=True)
    print(f"Open Safari: http://{HOST}:{PORT}", flush=True)
    print(f"Reading Mobius: {MOBIUS}", flush=True)
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    except OSError as exc:
        raise SystemExit(f"Cannot bind to {HOST}:{PORT}: {exc}")
