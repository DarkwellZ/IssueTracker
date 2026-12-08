"""Serveert dist/index.html alleen op deze computer, met Data verversen en Instellingen.

    python -m pipeline.serve [--port 8766] [--no-browser]     # daarna http://localhost:8766/

  GET  /              de tracker (dist/index.html), met de opgeslagen instellingen erin
  GET  /api/settings  de opgeslagen keuzes (data/settings.json)
  POST /api/settings  {sleutel: waarde of null}: samengevoegd in data/settings.json (null verwijdert de sleutel)
  POST /api/refresh   bron kopiëren en opnieuw bouwen; {"ok", "samenvatting"} of {"ok": false, "fout"}

Bindt aan 127.0.0.1: de pagina bevat engineering- en klantinformatie en mag niet vanaf het netwerk bereikbaar zijn.
Zelfde opzet als het engineeringdashboard (pipeline/serve.py daar).
"""
from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import build, config
from .config import ROOT

PAGE = ROOT / "dist" / "index.html"
_SLOCK, _BLOCK = threading.Lock(), threading.Lock()

# Getoond op / zolang dist/index.html niet bestaat (verse clone: data/ en dist/ staan niet in git).
NOT_BUILT = """<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VD-issuetracker</title><style>
body{font:15px/1.5 system-ui,sans-serif;max-width:680px;margin:48px auto;padding:0 16px;color:#1f2328}
input{font:inherit;width:100%;padding:6px 8px;margin:6px 0 12px;border:1px solid #ccc;border-radius:6px}
button{font:inherit;padding:8px 16px;border-radius:6px;border:1px solid #1f5fa8;background:#1f5fa8;color:#fff;cursor:pointer}
button:disabled{opacity:.5}.err{color:#b42318;white-space:pre-wrap}
</style></head><body>
<h1>Tracker nog niet gebouwd</h1>
<p>Er is nog geen <code>dist/index.html</code> op deze computer (die staat niet in git, net als de data).
Controleer het pad naar de ENG-PRO Data feedback-werkmap en klik op <b>Opslaan en bouwen</b>.</p>
<label>Pad naar de feedback-werkmap (.xlsm)<input id="pad" value="__PAD__"></label>
<button id="go">Opslaan en bouwen</button><p id="msg"></p>
<script>
const go=document.getElementById('go'),msg=document.getElementById('msg'),pad=document.getElementById('pad');
const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(r=>r.json());
go.onclick=async()=>{go.disabled=true;msg.className='';msg.textContent='Kopiëren en bouwen...';
  try{await post('api/settings',{'vdi-paths':JSON.stringify({feedback:pad.value.trim()})});
    const r=await post('api/refresh',{});if(!r.ok)throw new Error(r.fout);location.reload()}
  catch(e){msg.className='err';msg.textContent=e.message;go.disabled=false}};
</script></body></html>"""


def read_settings() -> dict:
    try:
        s = json.loads(config.SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return s if isinstance(s, dict) else {}


def update_settings(changes: dict) -> dict:
    """Voegt {sleutel: str | None} samen in data/settings.json (eerst naar een tijdelijk bestand, nooit een half bestand)."""
    with _SLOCK:
        s = read_settings()
        for k, v in changes.items():
            if not isinstance(k, str) or not k.startswith("vdi-"):
                continue
            if v is None:
                s.pop(k, None)
            elif isinstance(v, str):
                s[k] = v
        config.SETTINGS.parent.mkdir(exist_ok=True)
        tmp = config.SETTINGS.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(config.SETTINGS)
        return s


def current_source() -> str:
    return str(config.load_config().get("sources", {}).get("feedback") or "")


def page_with_settings() -> bytes:
    saved = {"settings": read_settings(), "bron": current_source()}
    js = json.dumps(saved, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.read_text(encoding="utf-8").replace("/*__SAVED__*/null", js, 1).encode("utf-8")


def refresh() -> dict:
    if not _BLOCK.acquire(blocking=False):
        return {"ok": False, "fout": "er loopt al een verversing"}
    try:
        d = build.run(config.load_config())
        s = build.summary(d)
        print(s, flush=True)
        return {"ok": True, "samenvatting": s}
    except Exception as e:  # meld het aan de pagina
        print(f"verversen mislukt: {e}", flush=True)
        return {"ok": False, "fout": f"{type(e).__name__}: {e}"}
    finally:
        _BLOCK.release()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            if not PAGE.exists():
                pad = current_source().replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
                return self._send(404, NOT_BUILT.replace("__PAD__", pad).encode("utf-8"), "text/html; charset=utf-8")
            return self._send(200, page_with_settings(), "text/html; charset=utf-8")
        if path == "/api/settings":
            return self._json(200, read_settings())
        self._send(404, b"not found", "text/plain")

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))  # eerst lezen: een ongelezen body reset de verbinding
        if self.path not in ("/api/refresh", "/api/settings"):
            return self._send(404, b"not found", "text/plain")
        # alleen de pagina zelf mag hier posten (blokkeert cross-site formulierposts naar localhost)
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self._json(415, {"error": "expected application/json"})
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            return self._json(400, {"error": "bad json"})
        if not isinstance(body, dict):
            return self._json(400, {"error": "expected an object"})
        if self.path == "/api/settings":
            update_settings(body)
            return self._json(200, {"ok": True})
        r = refresh()
        self._json(200 if r["ok"] else 500, r)

    def log_message(self, fmt, *args):  # console blijft voor de verversingslog
        pass


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    print("Data verversen...", flush=True)
    refresh()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://localhost:{a.port}/"
    print(f"VD-issuetracker op {url} (Ctrl+C om te stoppen)", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
