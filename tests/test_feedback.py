import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import build, config, feedback  # noqa: E402


@pytest.fixture(scope="session")
def sample():
    subprocess.run([sys.executable, str(ROOT / "make_sample_data.py")], check=True)
    return ROOT / "sample" / "feedback_sample.xlsx"


@pytest.fixture(scope="session")
def cfg():
    return tomllib.loads((ROOT / "config" / "tracker.toml").read_text(encoding="utf-8"))


def test_parse_counts_and_keys(sample, cfg):
    d = feedback.parse(sample, cfg)
    assert sum(i["bron"] == "FIT" for i in d["issues"]) == 30
    assert sum(i["bron"] == "Service" for i in d["issues"]) == 25
    keys = [i["key"] for i in d["issues"]]
    assert len(keys) == len(set(keys)), "keys moeten uniek zijn, ook bij dubbele bronnummers"


def test_duplicate_service_number_reported(sample, cfg):
    d = feedback.parse(sample, cfg)
    assert any("T269003-1" in m for m in d["meldingen"])


def test_cleaning_and_mapping(sample, cfg):
    d = feedback.parse(sample, cfg)
    fit = [i for i in d["issues"] if i["bron"] == "FIT"]
    assert all(i["machinetype"] == i["machinetype"].strip() for i in fit)
    assert {i["ernst"] for i in fit} <= {"Minor", "Major", None}
    assert all(i["categorie"] in {"mechanisch", "elektrisch", "software", "safety", "compliance", "overig"} for i in d["issues"])
    assert any(i["vd_kandidaat"] for i in fit)


def test_machine_ref():
    r = feedback.parse_machine_ref("Klant A/P1454-1/eDF/3356")
    assert r == {"project": "P1454", "volgnr": 1, "machinetype": "eDF", "serienummer": "3356", "klant": "Klant A"}
    assert feedback.parse_machine_ref("Klant B/P1218/EVY 1.0/3070")["volgnr"] is None
    assert feedback.parse_machine_ref("rommel") == {}


def test_service_relevance(sample, cfg):
    d = feedback.parse(sample, cfg)
    svc = [i for i in d["issues"] if i["bron"] == "Service"]
    assert any(i["relevant"] for i in svc) and not all(i["relevant"] for i in svc)


def test_build_writes_single_html(sample, tmp_path):
    data = build.run(config.load_config(saved=False), sample, tmp_path)
    html = (tmp_path / "dist" / "index.html").read_text(encoding="utf-8")
    assert "window.TRACKER_DATA" in html and "/*APP*/" not in html
    saved = json.loads((tmp_path / "data" / "data.json").read_text(encoding="utf-8"))
    assert saved["importbatches"][0]["sha256"] == data["importbatches"][0]["sha256"]


def test_parse_closes_workbook(sample, cfg, monkeypatch):
    """Een open handle op de kopie blokkeert op Windows de volgende verversing."""
    real, opened = feedback.openpyxl.load_workbook, []

    def spy(*a, **k):
        wb = real(*a, **k)
        opened.append(wb)
        return wb
    monkeypatch.setattr(feedback.openpyxl, "load_workbook", spy)
    feedback.parse(sample, cfg)
    assert opened and all(wb._archive.fp is None for wb in opened)


def test_refresh_twice_replaces_copy(sample, tmp_path):
    build.run(config.load_config(saved=False), sample, tmp_path)
    build.run(config.load_config(saved=False), sample, tmp_path)
    assert (tmp_path / "data" / "feedback.xlsx").exists()
