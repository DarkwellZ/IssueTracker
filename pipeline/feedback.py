"""Parser voor de ENG-PRO Data feedback-werkmap (FIT, service, machines).

Leest alleen een kopie van het bestand. De bron blijft leidend: elke build
begint opnieuw vanaf het bestand, er wordt niets teruggeschreven.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
from collections import Counter
from pathlib import Path

import openpyxl

REF_RE = re.compile(r"^(?P<klant>.*)/(?P<project>P\d+)(?:-(?P<volgnr>\d+))?/(?P<type>[^/]*)/(?P<serie>.*)$")


def clean(v):
    """Spaties weg, lege/placeholder-waarden naar None."""
    if v is None:
        return None
    if isinstance(v, str):
        v = re.sub(r"\s+", " ", v).strip()
        if v in ("", "None", "N/A", "00-00-0000"):
            return None
    return v


def iso(v):
    if isinstance(v, dt.datetime):
        return v.isoformat(timespec="seconds")
    if isinstance(v, dt.date):
        return v.isoformat()
    return None


def copy_source(src: Path, workdir: Path) -> Path:
    """Kopieer het bronbestand naar de werkmap; lees nooit het origineel."""
    workdir.mkdir(parents=True, exist_ok=True)
    dst = workdir / f"feedback_copy{src.suffix}"
    shutil.copy2(src, dst)
    return dst


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rows(wb, sheet):
    ws = wb[sheet]
    it = ws.iter_rows(values_only=True)
    hdr = [clean(h) for h in next(it)]
    for r in it:
        if r and clean(r[0]):
            yield {h: r[i] for i, h in enumerate(hdr) if h and i < len(r)}


def parse_machine_ref(pname):
    """'Klant/P1454-1/eDF/3356' -> project, volgnr, type, serie. Klantnaam wordt apart gehouden."""
    m = REF_RE.match(clean(pname) or "")
    if not m:
        return {}
    return {
        "project": m["project"],
        "volgnr": int(m["volgnr"]) if m["volgnr"] else None,
        "machinetype": clean(m["type"]),
        "serienummer": clean(m["serie"]),
        "klant": clean(m["klant"]),
    }


def categorie(groep, mapping):
    g = clean(groep)
    if not g:
        return "overig"
    return mapping.get(g, "overig")


def parse(path: Path, cfg: dict) -> dict:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_vba=False)
    catmap = cfg.get("categorie", {})
    scfg = cfg.get("service", {})
    meldingen: list[str] = []

    machines = {}
    for r in _rows(wb, "PDatabase"):
        ref = parse_machine_ref(r.get("Pname"))
        pname = clean(r.get("Pname"))
        if not ref:
            meldingen.append(f"Machine met onleesbare Pname overgeslagen: {pname!r}")
            continue
        machines[pname] = {
            "id": pname,
            **ref,
            "fase": clean(r.get("Pphase")),
            "fit_status": clean(r.get("FITstatus")),
            "fat_status": clean(r.get("FATstatus")),
            "bouwjaar": clean(str(r.get("Buildyear"))) if r.get("Buildyear") else None,
        }

    # Pname verschilt tussen tabbladen (klantnaam, volgnummer, typeomschrijving).
    # Koppel daarom op project + serienummer, met serienummer alleen als dat uniek is.
    by_proj_serial = {(m["project"], str(m["serienummer"])): m["id"] for m in machines.values()}
    serial_count = Counter(str(m["serienummer"]) for m in machines.values())
    by_serial = {str(m["serienummer"]): m["id"] for m in machines.values() if serial_count[str(m["serienummer"])] == 1}

    def find_machine(project, serial):
        s = clean(str(serial)) if serial is not None else None
        if not s:
            return None
        return by_proj_serial.get((project, s)) or by_serial.get(s)

    issues = []
    seen = Counter()

    for r in _rows(wb, "FDatabase"):
        bid = clean(r.get("Fnumber"))
        seen[("FIT", bid)] += 1
        pname = clean(r.get("Pname"))
        ref = parse_machine_ref(pname)
        sub = clean(r.get("Subgroup"))
        issues.append({
            "key": f"FIT:{bid}",
            "bron": "FIT",
            "bron_id": bid,
            "machine_id": find_machine(ref.get("project"), r.get("Serial") or ref.get("serienummer")),
            "project": ref.get("project"),
            "machinetype": clean(r.get("Mtype")) or ref.get("machinetype"),
            "serienummer": clean(str(r.get("Serial"))) if r.get("Serial") else ref.get("serienummer"),
            "klant": clean(r.get("Customer")),
            "titel": clean(r.get("Description")) or " / ".join(x for x in [sub, clean(r.get("Item"))] if x) or "(geen omschrijving)",
            "omschrijving": clean(r.get("Description")),
            "categorie": categorie(r.get("Maingroup"), catmap),
            "hoofdgroep": clean(r.get("Maingroup")),
            "subgroep": sub,
            "item": clean(r.get("Item")),
            "ernst": clean(r.get("Fault")),
            "verantwoordelijke": clean(r.get("Responsible")),
            "bron_status": clean(r.get("Sfault")),
            "open": (clean(r.get("Sfault")) or "").lower() != "closed",
            "oplossing": clean(r.get("Tsolution")),
            "engineering_feedback": clean(r.get("EPfeedback")),
            "datum": iso(r.get("Date & Time")),
            "gemeld_door": clean(r.get("Username")),
            "vd_kandidaat": bool(sub and sub.lower().startswith("vd ")),
            "relevant": True,
        })

    prefixes = tuple(scfg.get("eigenaar_prefix", []))
    statussen = {s.lower() for s in scfg.get("statussen", [])}
    groepen = {g.lower() for g in scfg.get("hoofdgroepen", [])}
    for r in _rows(wb, "TDatabase"):
        bid = clean(r.get("Tnumber"))
        seen[("Service", bid)] += 1
        status = clean(r.get("Tstatus"))
        owner = clean(r.get("Owner"))
        groep = clean(r.get("Main Group / Request"))
        relevant = bool(
            (owner and owner.startswith(prefixes))
            or (status and status.lower() in statussen)
            or (groep and groep.lower() in groepen)
        )
        key = f"Service:{bid}"
        if seen[("Service", bid)] > 1:
            key = f"{key}#{seen[('Service', bid)]}"
        issues.append({
            "key": key,
            "bron": "Service",
            "bron_id": bid,
            "machine_id": find_machine(clean(r.get("Project nr.")), r.get("Serialnr.")),
            "project": clean(r.get("Project nr.")),
            "machinetype": clean(r.get("Machine type")),
            "serienummer": clean(str(r.get("Serialnr."))) if r.get("Serialnr.") else None,
            "klant": clean(r.get("Customer")),
            "titel": (clean(r.get("Description")) or "(geen omschrijving)").split("\n")[0][:160],
            "omschrijving": clean(r.get("Description")),
            "categorie": categorie(groep, catmap),
            "hoofdgroep": groep,
            "subgroep": clean(r.get("Subgroup")),
            "item": None,
            "ernst": None,
            "verantwoordelijke": owner,
            "bron_status": status,
            "open": (status or "").lower() not in ("completed", "rejected"),
            "oplossing": clean(r.get("Tsolution")),
            "engineering_feedback": clean(r.get("EPfeedback")),
            "datum": iso(r.get("Date open")),
            "gemeld_door": clean(r.get("Employee")),
            "garantie": clean(r.get("War")),
            "vd_kandidaat": False,
            "relevant": relevant,
        })

    for (bron, bid), n in seen.items():
        if n > 1:
            meldingen.append(f"Dubbel nummer in bron {bron}: {bid} ({n}x)")
    for i in issues:
        if not i["machine_id"] and i["bron"] == "FIT":
            meldingen.append(f"{i['bron_id']}: geen machine gevonden in machineregister")

    return {"machines": list(machines.values()), "issues": issues, "meldingen": meldingen}
