"""Bouw: parsers -> data/data.json -> dist/index.html (één bestand, werkt zonder server).

Gebruik:  python -m pipeline.build [--config config/tracker.toml] [--bron pad/naar.xlsm]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import tomllib
from pathlib import Path

from . import feedback

ROOT = Path(__file__).resolve().parent.parent


def run(config: Path, bron: Path | None = None, out_dir: Path | None = None) -> dict:
    cfg = tomllib.loads(config.read_text(encoding="utf-8"))
    src = Path(bron or cfg["bronnen"]["feedback_xlsm"])
    if not src.is_absolute():
        src = ROOT / src
    work = ROOT / cfg["bronnen"].get("werkmap", "work")
    copy = feedback.copy_source(src, work)
    parsed = feedback.parse(copy, cfg)
    data = {
        "gebouwd_op": dt.datetime.now().isoformat(timespec="seconds"),
        "importbatches": [{
            "bron": "ENG-PRO Data feedback",
            "bestand": src.name,
            "sha256": feedback.sha256(copy),
            "aantal_fit": sum(1 for i in parsed["issues"] if i["bron"] == "FIT"),
            "aantal_service": sum(1 for i in parsed["issues"] if i["bron"] == "Service"),
            "aantal_machines": len(parsed["machines"]),
            "meldingen": parsed["meldingen"],
        }],
        "config": {"oud_na_dagen": cfg.get("deadline", {}).get("oud_na_dagen", 60)},
        "machines": parsed["machines"],
        "issues": parsed["issues"],
    }
    out_dir = out_dir or ROOT
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    build_site(data, out_dir / "dist" / "index.html")
    return data


def build_site(data: dict, target: Path) -> None:
    tpl = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = tpl.replace("/*DATA*/", f"window.TRACKER_DATA = {payload};").replace("/*APP*/", js)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=ROOT / "config" / "tracker.toml")
    ap.add_argument("--bron", type=Path)
    a = ap.parse_args()
    d = run(a.config, a.bron)
    b = d["importbatches"][0]
    print(f"FIT {b['aantal_fit']}, service {b['aantal_service']}, machines {b['aantal_machines']}, meldingen {len(b['meldingen'])}")
