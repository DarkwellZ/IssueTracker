"""Bouw: bron kopiëren -> parsers -> data/data.json -> dist/index.html (één bestand, werkt ook zonder server).

    python -m pipeline.build                 # bron uit config (tracker.toml, local.toml, Instellingen)
    python -m pipeline.build --bron pad.xlsx # eenmalig een ander bestand
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from . import feedback
from .config import ROOT, load_config

DATA = ROOT / "data"
COPY = DATA / "feedback.xlsm"


def run(cfg: dict | None = None, bron: str | Path | None = None, out_dir: Path | None = None) -> dict:
    cfg = cfg or load_config()
    out_dir = out_dir or ROOT
    src = bron or cfg.get("sources", {}).get("feedback")
    if not src:
        raise ValueError("Geen bronbestand ingesteld: [sources] feedback in config, of onder Instellingen")
    copy = feedback.copy_source(src, out_dir / "data" / ("feedback" + Path(str(src)).suffix))
    parsed = feedback.parse(copy, cfg)
    data = {
        "gebouwd_op": dt.datetime.now().isoformat(timespec="seconds"),
        "importbatches": [{
            "bron": "ENG-PRO Data feedback",
            "bestand": Path(str(src)).name,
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


def summary(d: dict) -> str:
    b = d["importbatches"][0]
    return f"FIT {b['aantal_fit']}, service {b['aantal_service']}, machines {b['aantal_machines']}, meldingen {len(b['meldingen'])}"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, help="ander configbestand (zonder local.toml)")
    ap.add_argument("--bron", help="eenmalig een ander bronbestand")
    a = ap.parse_args(argv)
    print(summary(run(load_config(a.config), a.bron)))


if __name__ == "__main__":
    main()
