#!/usr/bin/env python3
"""TVL Studio — standalone served web app on lisacore (same engine as the plugin).

Stdlib only. Login-protected + noindex (standing rule). Serves the pipeline UI
and a JSON API over the SAME engine the desktop plugin and agent tools use, so
there is one source of truth. Port 8794 (Academy 8793, Vault 8792, Files 8791).

Credentials from env: TVL_STUDIO_USER (default tvladmin), TVL_STUDIO_PASS.
"""
import hmac
import json
import os
import secrets
import sys
import tempfile
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"

# Import the engine as a package (hyphenated dir can't be imported directly).
_shim = Path(tempfile.mkdtemp(prefix="tvl-studio-server-"))
_link = _shim / "tvl_studio"
if not _link.exists():
    _link.symlink_to(ROOT, target_is_directory=True)
sys.path.insert(0, str(_shim))
from tvl_studio.engine import brands, models, pipeline, predictability, storyboard  # noqa: E402

USER = os.environ.get("TVL_STUDIO_USER", "tvladmin")
PASS = os.environ.get("TVL_STUDIO_PASS", "")
PORT = int(os.environ.get("TVL_STUDIO_PORT", "8794"))
SESSIONS = set()

LOGIN = """<!doctype html><html><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TVL Studio — sign in</title>
<style>
:root{--bg:#0a0e1a;--panel:#0f1524;--line:#1f2937;--text:#f1f5f9;--muted:#94a3b8;--cyan:#22d3ee;--violet:#8b5cf6;
--mono:'JetBrains Mono',ui-monospace,monospace;--disp:'Space Grotesk','Segoe UI',sans-serif}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--text);font-family:var(--mono);display:flex;align-items:center;justify-content:center}
.card{width:340px;padding:28px 26px;border:1px solid var(--line);border-radius:16px;background:var(--panel)}
.brand{display:flex;align-items:center;gap:10px;margin-bottom:22px}
.brand b{font-family:var(--disp);font-size:16px}
.brand span{display:block;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);margin-top:2px}
label{display:block;font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);margin:14px 0 6px}
input{width:100%;padding:11px 12px;border-radius:9px;border:1px solid var(--line);background:#090b12;color:var(--text);font:inherit;font-size:13px}
input:focus{outline:none;border-color:var(--cyan)}
button{width:100%;margin-top:20px;padding:12px;border-radius:10px;border:1px solid var(--violet);background:rgba(139,92,246,.14);color:var(--text);font:inherit;font-size:11px;letter-spacing:.1em;text-transform:uppercase;cursor:pointer}
.err{margin-top:14px;font-size:11px;color:#f87171;min-height:14px}
</style></head><body>
<form class="card" method="post" action="/login">
  <div class="brand"><svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M3 13.2 H7.2 L9.8 6.8 L13.8 16.6 L16.4 10.6 H21" stroke="#22d3ee" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="3" cy="13.2" r="2.1" fill="#0a0e1a" stroke="#22d3ee" stroke-width="1.6"/><circle cx="9.8" cy="6.8" r="1.9" fill="#8b5cf6"/><circle cx="21" cy="10.6" r="2.5" fill="#22d3ee"/></svg>
  <div><b>TVL STUDIO</b><span>channel pipeline</span></div></div>
  <label>Username</label><input name="username" autocomplete="username" autofocus>
  <label>Password</label><input name="password" type="password" autocomplete="current-password">
  <button type="submit">Sign in</button>
  <div class="err">__ERR__</div>
</form></body></html>"""


def _detail(pid):
    proj = storyboard.load(pid)
    try:
        prediction = predictability.predict(proj)
    except Exception:  # noqa: BLE001
        prediction = None
    return {"project": storyboard.summary(proj), "cast": proj["cast"],
            "shots": proj["shots"], "pipeline": pipeline.status(proj),
            "prediction": prediction, "film": proj.get("film"),
            "next_action": storyboard.next_action(proj)}


def _meta(pid=None):
    shots = len(storyboard.load(pid)["shots"]) if pid else 15
    return {"channels": pipeline.CHANNELS, "brands": [k["id"] for k in brands.list_kits()],
            "models": models.catalogue(),
            "recommend": {k: models.recommend(k)["id"] for k in ("image", "video", "voice", "render", "llm")},
            "cost": models.estimate(shots, minutes=3.0)}


class H(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _authed(self):
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "tvlstudio" and v in SESSIONS:
                return True
        return False

    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj), "application/json")

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if not self._authed():
            return self._send(200, LOGIN.replace("__ERR__", ""), "text/html; charset=utf-8")
        if path in ("/", "/index.html"):
            return self._send(200, (PUBLIC / "index.html").read_text(), "text/html; charset=utf-8")
        if path == "/api/projects":
            return self._json({"projects": storyboard.list_projects()})
        if path == "/api/meta":
            return self._json(_meta())
        if path.startswith("/api/project/"):
            pid = path[len("/api/project/"):]
            try:
                return self._json(_detail(pid))
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
        rel = path.lstrip("/")
        fp = (PUBLIC / rel).resolve()
        if fp.is_file() and str(fp).startswith(str(PUBLIC.resolve())):
            ctype = {".css": "text/css", ".js": "application/javascript", ".svg": "image/svg+xml"}.get(fp.suffix, "text/plain")
            return self._send(200, fp.read_bytes(), ctype)
        return self._send(404, "not found", "text/plain")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        n = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(n).decode() if n else ""
        if path == "/login":
            form = urllib.parse.parse_qs(raw)
            u = form.get("username", [""])[0]
            p = form.get("password", [""])[0]
            if PASS and hmac.compare_digest(u, USER) and hmac.compare_digest(p, PASS):
                tok = secrets.token_hex(24)
                SESSIONS.add(tok)
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Set-Cookie", f"tvlstudio={tok}; Path=/; HttpOnly; SameSite=Strict; Max-Age=14400")
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self._send(200, LOGIN.replace("__ERR__", "Those details were not recognised."), "text/html; charset=utf-8")
            return
        if not self._authed():
            return self._json({"error": "unauthorized"}, 401)
        try:
            body = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        try:
            if path == "/api/import":
                proj = storyboard.create(body["name"], body["script"], body.get("brand", brands.DEFAULT_KIT),
                                         body.get("style", ""), body.get("captions"))
                return self._json(_detail(proj["id"]))
            if path.startswith("/api/project/") and path.endswith("/advance"):
                pid = path[len("/api/project/"):-len("/advance")]
                return self._json(pipeline.advance(pid, body["stage"], body.get("data", {})))
            if path.startswith("/api/project/") and path.endswith("/brand"):
                pid = path[len("/api/project/"):-len("/brand")]
                return self._json(_detail(storyboard.set_brand(pid, body["brand"])["id"]))
        except (ValueError, KeyError, RuntimeError) as e:
            return self._json({"error": str(e)}, 400)
        return self._json({"error": "not found"}, 404)


if __name__ == "__main__":
    if not PASS:
        print("WARNING: TVL_STUDIO_PASS not set — login will reject everyone.")
    print(f"TVL Studio on 0.0.0.0:{PORT} (user {USER})")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
