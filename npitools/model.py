"""Load and validate the lab data: procedures, equipment, personnel, build records.

All files are YAML. A procedure is a list of steps; each step says what the
technician does, which tools and certification it needs, whether it is
ESD-sensitive, and (optionally) a measurement with limits or an inspector
buy-off.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml


class DataError(ValueError):
    """A data file is malformed or refers to something that does not exist."""


STEP_KEYS = {"id", "text", "tools", "cert", "esd", "measure", "inspect", "hold"}
MEASURE_KEYS = {"name", "unit", "min", "max"}


def _date(v, where):
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError as e:
        raise DataError(f"{where}: bad date {v!r}") from e


def load_yaml(path):
    data = yaml.safe_load(Path(path).read_text())
    if data is None:
        raise DataError(f"{path}: empty file")
    return data


def load_procedure(path):
    p = load_yaml(path)
    for k in ("doc", "rev", "title", "kind", "steps"):
        if k not in p:
            raise DataError(f"{path}: missing '{k}'")
    if p["kind"] not in ("build", "repair"):
        raise DataError(f"{path}: kind must be build or repair")
    ids = set()
    for s in p["steps"]:
        extra = set(s) - STEP_KEYS
        if extra:
            raise DataError(f"{path} step {s.get('id')}: unknown keys {sorted(map(str, extra))}")
        if "id" not in s or "text" not in s:
            raise DataError(f"{path}: every step needs id and text")
        if s["id"] in ids:
            raise DataError(f"{path}: duplicate step id {s['id']}")
        ids.add(s["id"])
        if not isinstance(s.get("esd"), bool):
            raise DataError(f"{path} step {s['id']}: esd must be true or false")
        m = s.get("measure")
        if m is not None:
            if set(m) != MEASURE_KEYS:
                raise DataError(f"{path} step {s['id']}: measure needs exactly {sorted(MEASURE_KEYS)}")
            if m["min"] > m["max"]:
                raise DataError(f"{path} step {s['id']}: measure min is above max")
        s.setdefault("tools", [])
        s.setdefault("cert", None)
        s.setdefault("inspect", False)
        s.setdefault("hold", False)
    return p


def load_equipment(path):
    out = {}
    for e in load_yaml(path)["equipment"]:
        where = f"equipment {e.get('id')}"
        out[e["id"]] = {
            "name": e["name"],
            "cal_due": _date(e["cal_due"], where) if e.get("cal_due") else None,
            "pm_interval_days": int(e.get("pm_interval_days", 0)),
            "last_pm": _date(e["last_pm"], where) if e.get("last_pm") else None,
            "status": e.get("status", "in_service"),
        }
    return out


def load_personnel(path):
    out = {}
    for p in load_yaml(path)["personnel"]:
        certs = {c["name"]: _date(c["expires"], f"{p['id']} {c['name']}") for c in p.get("certs", [])}
        out[p["id"]] = {"name": p["name"], "role": p["role"], "certs": certs}
    return out


def load_records(path):
    recs = load_yaml(path)["records"]
    for r in recs:
        r["date"] = _date(r["date"], f"record {r.get('serial')}")
    return recs


def check_references(proc, equipment, personnel_certs):
    """Every tool and certification a procedure names must exist."""
    problems = []
    for s in proc["steps"]:
        for t in s["tools"]:
            if t not in equipment:
                problems.append(f"{proc['doc']} step {s['id']}: unknown tool {t}")
        if s["cert"] and s["cert"] not in personnel_certs:
            problems.append(f"{proc['doc']} step {s['id']}: no technician holds certification {s['cert']!r}")
    return problems
