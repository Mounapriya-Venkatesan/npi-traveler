"""Readiness gate (before a build) and audit (after a build).

Readiness answers: can this technician run this procedure today with these
tools?  Audit answers: does this completed build record show the procedure
was followed and every measurement was in limits?  Every out-of-limit
measurement becomes a nonconformance report (NCR).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field


@dataclass
class Issue:
    kind: str        # e.g. tool_calibration, operator_cert, esd_check, step_order, out_of_limit
    serial: str
    step: str | None
    detail: str


@dataclass
class NCR:
    number: str
    serial: str
    procedure: str
    step: str
    defect: str
    measured: float
    limits: tuple
    disposition: str = "OPEN: pending MRB review"


@dataclass
class AuditResult:
    serial: str
    procedure: str
    first_pass: bool
    issues: list = field(default_factory=list)
    ncrs: list = field(default_factory=list)


def tool_ok(tool_id, day, equipment):
    """A tool is usable when it is in service, in calibration, and not overdue for maintenance."""
    e = equipment.get(tool_id)
    if e is None:
        return False, "unknown tool"
    if e["status"] != "in_service":
        return False, f"status is {e['status']}"
    if e["cal_due"] is not None and day > e["cal_due"]:
        return False, f"calibration expired {e['cal_due']}"
    if e["pm_interval_days"] and e["last_pm"] is not None:
        pm_due = e["last_pm"] + dt.timedelta(days=e["pm_interval_days"])
        if day > pm_due:
            return False, f"preventive maintenance overdue since {pm_due}"
    return True, ""


def cert_ok(person, cert, day):
    if cert is None:
        return True, ""
    exp = person["certs"].get(cert)
    if exp is None:
        return False, f"not certified for {cert}"
    if day > exp:
        return False, f"{cert} certification expired {exp}"
    return True, ""


def readiness(proc, operator_id, day, equipment, personnel, esd_checked_today):
    """Return (go, reasons) for running `proc` today."""
    reasons = []
    person = personnel.get(operator_id)
    if person is None:
        return False, [f"unknown operator {operator_id}"]
    needs_esd = any(s["esd"] for s in proc["steps"])
    if needs_esd and not esd_checked_today:
        reasons.append("ESD wrist strap / workstation check not logged today")
    if needs_esd and not any(s["cert"] == "ESD" for s in proc["steps"]):   # avoid reporting it twice
        ok, why = cert_ok(person, "ESD", day)
        if not ok:
            reasons.append(f"operator {operator_id}: {why}")
    for s in proc["steps"]:
        for t in s["tools"]:
            ok, why = tool_ok(t, day, equipment)
            if not ok:
                reasons.append(f"step {s['id']}: tool {t} {why}")
        ok, why = cert_ok(person, s["cert"], day)
        if not ok:
            reasons.append(f"step {s['id']}: operator {operator_id} {why}")
    return (not reasons), sorted(set(reasons))


def audit(proc, rec, equipment, personnel, ncr_counter):
    """Check one completed build record against its procedure."""
    res = AuditResult(rec["serial"], proc["doc"], first_pass=True)
    day, op = rec["date"], rec["operator"]
    person = personnel.get(op)
    steps = {s["id"]: s for s in proc["steps"]}
    done = [x["step"] for x in rec["steps"]]

    def issue(kind, step, detail):
        res.issues.append(Issue(kind, rec["serial"], step, detail))

    if [s["id"] for s in proc["steps"]] != done:
        missing = [s for s in steps if s not in done]
        issue("step_order", None, f"steps done {done}; missing {missing}" if missing else f"steps out of order: {done}")
    if any(s["esd"] for s in proc["steps"]) and not rec.get("esd_check", False):
        issue("esd_check", None, "no ESD check logged for an ESD-sensitive build")
    if person is None:
        issue("operator_cert", None, f"unknown operator {op}")

    for x in rec["steps"]:
        s = steps.get(x["step"])
        if s is None:
            issue("step_order", x["step"], "step not in procedure")
            continue
        for t in x.get("tools", []):
            ok, why = tool_ok(t, day, equipment)
            if not ok:
                issue("tool_calibration", s["id"], f"tool {t} {why}")
        if person is not None:
            ok, why = cert_ok(person, s["cert"], day)
            if not ok:
                issue("operator_cert", s["id"], why)
        if s["inspect"] and not x.get("inspector"):
            issue("missing_buyoff", s["id"], "inspection point has no inspector buy-off")
        m = s.get("measure")
        if m is not None:
            v = x.get("value")
            if v is None:
                issue("missing_measurement", s["id"], f"no {m['name']} recorded")
            elif not (m["min"] <= v <= m["max"]):
                ncr_counter[0] += 1
                n = NCR(f"NCR-{ncr_counter[0]:04d}", rec["serial"], proc["doc"], s["id"],
                        m["name"], v, (m["min"], m["max"]))
                res.ncrs.append(n)
                issue("out_of_limit", s["id"], f"{m['name']} {v} {m['unit']} outside {m['min']}-{m['max']}")
    res.first_pass = not res.issues
    return res


def maintenance_due(equipment, today, horizon_days=30):
    """Calibrations and preventive maintenance due or overdue within the horizon."""
    rows = []
    end = today + dt.timedelta(days=horizon_days)
    for tid, e in sorted(equipment.items()):
        if e["cal_due"] is not None and e["cal_due"] <= end:
            rows.append((tid, e["name"], "calibration", e["cal_due"], "OVERDUE" if e["cal_due"] < today else "due"))
        if e["pm_interval_days"] and e["last_pm"] is not None:
            nxt = e["last_pm"] + dt.timedelta(days=e["pm_interval_days"])
            if nxt <= end:
                rows.append((tid, e["name"], "preventive maintenance", nxt, "OVERDUE" if nxt < today else "due"))
    return sorted(rows, key=lambda r: r[3])


def training_gaps(personnel, procs, today, horizon_days=30):
    """Certifications that are missing, expired or expiring for each technician."""
    needed = sorted({s["cert"] for p in procs for s in p["steps"] if s["cert"]} |
                    ({"ESD"} if any(s["esd"] for p in procs for s in p["steps"]) else set()))
    end = today + dt.timedelta(days=horizon_days)
    rows = []
    for pid, p in sorted(personnel.items()):
        if p["role"] != "technician":
            continue
        for c in needed:
            exp = p["certs"].get(c)
            if exp is None:
                rows.append((pid, p["name"], c, None, "MISSING"))
            elif exp < today:
                rows.append((pid, p["name"], c, exp, "EXPIRED"))
            elif exp <= end:
                rows.append((pid, p["name"], c, exp, "expiring"))
    return rows, needed
