import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import config, serve  # noqa: E402


def test_user_relative():
    assert config.user_relative(r"C:\Users\iemand\Hencon B.V\x.xlsm") == "~/Hencon B.V/x.xlsm"
    assert config.user_relative(r"\\server\share\x.xlsm") == r"\\server\share\x.xlsm"


def test_saved_path_overrides_config(tmp_path):
    s = tmp_path / "settings.json"
    s.write_text(json.dumps({"vdi-paths": json.dumps({"feedback": r"C:\Users\a\Q\f.xlsm", "onbekend": "x"})}))
    cfg = config.load_config(settings=s)
    assert cfg["sources"]["feedback"] == "~/Q/f.xlsm"
    assert "onbekend" not in cfg["sources"]


def test_default_source_from_toml(tmp_path):
    cfg = config.load_config(settings=tmp_path / "geen.json")
    assert cfg["sources"]["feedback"].endswith("Hencon ENG-PRO Data feedback-Hencon-4006.xlsm")


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SETTINGS", tmp_path / "settings.json")
    monkeypatch.setattr(serve, "PAGE", tmp_path / "index.html")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url, body, ctype="application/json"):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": ctype}, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def test_settings_roundtrip_and_not_built(server):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(server + "/")
    assert e.value.code == 404 and b"Opslaan en bouwen" in e.value.read()
    assert _post(server + "/api/settings", {"vdi-paths": json.dumps({"feedback": "~/x.xlsm"}), "anders": "y"})[0] == 200
    with urllib.request.urlopen(server + "/api/settings") as r:
        assert json.loads(r.read()) == {"vdi-paths": json.dumps({"feedback": "~/x.xlsm"})}
    assert config.load_config()["sources"]["feedback"] == "~/x.xlsm"


def test_post_requires_json(server):
    assert _post(server + "/api/settings", {}, ctype="text/plain")[0] == 415


def test_refresh_reports_missing_source(server):
    _post(server + "/api/settings", {"vdi-paths": json.dumps({"feedback": "/bestaat/niet.xlsm"})})
    code, r = _post(server + "/api/refresh", {})
    assert code == 500 and not r["ok"] and "niet gevonden" in r["fout"]
