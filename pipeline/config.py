"""Laadt config/tracker.toml, met config/local.toml (git-ignored) daaroverheen, en de bestandslocaties die op de
pagina onder Instellingen zijn gekozen (data/settings.json, sleutel "vdi-paths") bovenop [sources].

Zelfde patroon als het engineeringdashboard: een pad in je gebruikersmap wordt bewaard als "~/...", zodat het voor
elke gebruiker werkt."""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "tracker.toml"
LOCAL_CONFIG = ROOT / "config" / "local.toml"
SETTINGS = ROOT / "data" / "settings.json"  # keuzes van de pagina, opgeslagen door pipeline.serve (git-ignored)
PATH_KEYS = ("feedback",)  # [sources]-sleutels die onder Instellingen te wijzigen zijn
_USER_DIR = re.compile(r"^(?:[A-Za-z]:)?[\\/]+Users[\\/]+[^\\/]+(?=[\\/]|$)", re.I)


def _merge(a: dict, b: dict) -> dict:
    for k, v in b.items():
        a[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return a


def user_relative(p: str) -> str:
    """C:\\Users\\<wie dan ook>\\x\\y -> ~/x/y."""
    p = p.strip().strip('"')
    m = _USER_DIR.match(p)
    return "~" + p[m.end():].replace("\\", "/") if m else p


def saved_paths(settings: Path | None = None) -> dict:
    """Bestandslocaties uit Instellingen ({[sources]-sleutel: pad}); {} als er geen zijn."""
    try:
        v = json.loads(json.loads((settings or SETTINGS).read_text(encoding="utf-8")).get("vdi-paths") or "{}")
    except (OSError, ValueError, AttributeError):
        return {}
    if not isinstance(v, dict):
        return {}
    return {k: user_relative(p) for k, p in v.items() if k in PATH_KEYS and isinstance(p, str) and p.strip()}


def load_config(path: str | Path | None = None, saved: bool = True, settings: Path | None = None) -> dict:
    with open(path or DEFAULT_CONFIG, "rb") as fh:
        cfg = tomllib.load(fh)
    if path is None and LOCAL_CONFIG.exists():
        with open(LOCAL_CONFIG, "rb") as fh:
            cfg = _merge(cfg, tomllib.load(fh))
    if saved:
        cfg.setdefault("sources", {}).update(saved_paths(settings))
    return cfg
