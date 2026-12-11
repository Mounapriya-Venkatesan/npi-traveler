"""Command line.

  python -m npitools traveler PROCEDURE.yaml [--serial S] [--out FILE]
  python -m npitools readiness PROCEDURE.yaml OPERATOR [--date YYYY-MM-DD] [--no-esd-check]
  python -m npitools report [--data DIR] [--date YYYY-MM-DD] [--out DIR]

`report` validates every procedure, audits every record, raises NCRs, and
writes travelers plus lab_report.md. Exit codes: 0 clean, 1 issues found or
NO-GO, 2 bad data.
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

from .model import DataError, check_references, load_equipment, load_personnel, load_procedure, load_records
from .report import lab_report, traveler, write
from .rules import audit, maintenance_due, readiness, training_gaps


def _load_all(data):
    data = Path(data)
    procs = {}
    for f in sorted((data / "procedures").glob("*.yaml")):
        p = load_procedure(f)
        procs[p["doc"]] = p
    equipment = load_equipment(data / "equipment.yaml")
    personnel = load_personnel(data / "personnel.yaml")
    all_certs = {c for p in personnel.values() for c in p["certs"]}
    problems = [x for p in procs.values() for x in check_references(p, equipment, all_certs)]
    if problems:
        raise DataError("; ".join(problems))
    return procs, equipment, personnel, load_records(data / "records.yaml")


def cmd_report(a):
    procs, equipment, personnel, records = _load_all(a.data)
    today = dt.date.fromisoformat(a.date)
    counter = [0]
    results = []
    for r in records:
        if r["procedure"] not in procs:
            raise DataError(f"record {r['serial']}: unknown procedure {r['procedure']}")
        results.append(audit(procs[r["procedure"]], r, equipment, personnel, counter))
    rows = []
    for op in sorted(p for p, v in personnel.items() if v["role"] == "technician"):
        for doc, proc in procs.items():
            go, why = readiness(proc, op, today, equipment, personnel, esd_checked_today=True)
            rows.append((op, doc, go, why))
    gaps, needed = training_gaps(personnel, procs.values(), today)
    out = Path(a.out)
    for doc, proc in procs.items():
        write(out / f"traveler_{doc}.md", traveler(proc))
    write(out / "lab_report.md", lab_report(results, maintenance_due(equipment, today), gaps, needed, rows, today))
    n_issues = sum(len(r.issues) for r in results)
    n_ncr = sum(len(r.ncrs) for r in results)
    fp = sum(r.first_pass for r in results)
    print(f"{len(results)} records audited: {fp} first-pass, {n_issues} issues, {n_ncr} NCRs -> {out}/lab_report.md")
    return 1 if n_issues else 0


def cmd_traveler(a):
    text = traveler(load_procedure(a.procedure), a.serial)
    if a.out:
        write(a.out, text)
    else:
        print(text)
    return 0


def cmd_readiness(a):
    procs, equipment, personnel, _ = _load_all(a.data)
    proc = load_procedure(a.procedure)
    go, why = readiness(proc, a.operator, dt.date.fromisoformat(a.date), equipment, personnel, not a.no_esd_check)
    print("GO" if go else "NO-GO")
    for w in why:
        print(" -", w)
    return 0 if go else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="npitools")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("--data", default="data")
    r.add_argument("--date", default="2026-12-11")
    r.add_argument("--out", default="reports")
    t = sub.add_parser("traveler")
    t.add_argument("procedure")
    t.add_argument("--serial", default="__________")
    t.add_argument("--out")
    g = sub.add_parser("readiness")
    g.add_argument("procedure")
    g.add_argument("operator")
    g.add_argument("--data", default="data")
    g.add_argument("--date", default="2026-12-11")
    g.add_argument("--no-esd-check", action="store_true")
    a = ap.parse_args(argv)
    try:
        return {"report": cmd_report, "traveler": cmd_traveler, "readiness": cmd_readiness}[a.cmd](a)
    except (DataError, OSError, KeyError) as e:
        print(f"Data error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
