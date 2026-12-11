import copy
import datetime as dt
from pathlib import Path

import pytest
import yaml

from npitools.__main__ import main
from npitools.model import DataError, check_references, load_equipment, load_personnel, load_procedure, load_records
from npitools.report import traveler
from npitools.rules import audit, maintenance_due, readiness, tool_ok, training_gaps

DATA = Path(__file__).resolve().parent.parent / "data"
BUILD = load_procedure(DATA / "procedures" / "PRC-1001_harness_build.yaml")
REPAIR = load_procedure(DATA / "procedures" / "PRC-2001_contact_rework.yaml")
EQ = load_equipment(DATA / "equipment.yaml")
PEOPLE = load_personnel(DATA / "personnel.yaml")
RECORDS = load_records(DATA / "records.yaml")
PROCS = {"PRC-1001": BUILD, "PRC-2001": REPAIR}
TODAY = dt.date(2026, 12, 11)


def run_audit():
    counter = [0]
    return [audit(PROCS[r["procedure"]], r, EQ, PEOPLE, counter) for r in RECORDS]


def test_procedures_reference_real_tools_and_certs():
    certs = {c for p in PEOPLE.values() for c in p["certs"]}
    assert check_references(BUILD, EQ, certs) == [] and check_references(REPAIR, EQ, certs) == []


def test_audit_totals_match_seeded_problems():
    res = run_audit()
    assert len(res) == 28
    assert sum(r.first_pass for r in res) == 12
    assert sum(len(r.issues) for r in res) == 16
    assert sum(len(r.ncrs) for r in res) == 7


@pytest.mark.parametrize("serial,kind,step", [
    ("HX-0003", "out_of_limit", "S030"), ("HX-0011", "out_of_limit", "S030"), ("HX-0022", "out_of_limit", "S030"),
    ("HX-0007", "out_of_limit", "S060"), ("HX-0016", "out_of_limit", "S060"), ("HX-0013", "out_of_limit", "S070"),
    ("HX-0005", "operator_cert", "S050"), ("HX-0015", "operator_cert", "S050"), ("HX-0020", "operator_cert", "S020"),
    ("HX-0021", "tool_calibration", "S030"), ("HX-0023", "tool_calibration", "S030"),
    ("HX-0009", "esd_check", None), ("HX-0012", "missing_buyoff", "S050"), ("HX-0017", "step_order", None),
])
def test_each_seeded_build_problem_is_found(serial, kind, step):
    found = {(i.serial, i.kind, i.step) for r in run_audit() for i in r.issues}
    assert (serial, kind, step) in found


def test_repair_problems_found():
    rep = [r for r in run_audit() if r.procedure == "PRC-2001"]
    kinds = {(r.serial, i.kind, i.step) for r in rep for i in r.issues}
    assert ("HX-0007", "out_of_limit", "R040") in kinds
    assert ("HX-0013", "tool_calibration", "R040") in kinds


def test_clean_build_passes():
    res = {r.serial: r for r in run_audit() if r.procedure == "PRC-1001"}
    assert res["HX-0001"].first_pass and not res["HX-0001"].issues


def test_ncr_numbers_are_sequential_and_unique():
    nums = [n.number for r in run_audit() for n in r.ncrs]
    assert nums == [f"NCR-{i:04d}" for i in range(1, 8)]


def test_limits_are_inclusive():
    rec = copy.deepcopy(next(r for r in RECORDS if r["serial"] == "HX-0001"))
    for s in rec["steps"]:
        if s["step"] == "S030":
            s["value"] = 0.65
    assert audit(BUILD, rec, EQ, PEOPLE, [0]).first_pass


def test_tool_rules():
    assert tool_ok("TW-03", dt.date(2026, 11, 30), EQ)[0]          # last valid day
    assert not tool_ok("TW-03", dt.date(2026, 12, 1), EQ)[0]
    assert not tool_ok("DMM-04", dt.date(2026, 12, 1), EQ)[0]      # out of service
    assert "maintenance overdue" in tool_ok("PT-01", TODAY, EQ)[1]


def test_readiness_gate():
    assert readiness(BUILD, "T01", TODAY, EQ, PEOPLE, True) == (True, [])
    go, why = readiness(BUILD, "T01", TODAY, EQ, PEOPLE, False)
    assert not go and any("ESD" in w for w in why)
    go, why = readiness(BUILD, "T03", TODAY, EQ, PEOPLE, True)
    assert not go and len(why) == 1 and "expired" in why[0]       # reported once, not twice
    assert not readiness(REPAIR, "T01", TODAY, EQ, PEOPLE, True)[0]  # pull tester PM overdue


def test_maintenance_and_training_reports():
    due = {(r[0], r[2], r[4]) for r in maintenance_due(EQ, TODAY)}
    assert ("PT-01", "preventive maintenance", "OVERDUE") in due
    assert ("TW-03", "calibration", "OVERDUE") in due
    assert ("CR-01", "calibration", "due") in due
    assert not any(r[0] == "DMM-03" for r in due)                 # due in May 2027
    gaps, needed = training_gaps(PEOPLE, PROCS.values(), TODAY)
    assert ("T02", "Soldering (J-STD-001)", "MISSING") in {(g[0], g[2], g[4]) for g in gaps}
    assert ("T03", "ESD", "EXPIRED") in {(g[0], g[2], g[4]) for g in gaps}
    assert not any(g[0] == "T01" for g in gaps)


def test_traveler_lists_every_step_and_limits():
    t = traveler(BUILD, "HX-0099")
    assert all(s["id"] in t for s in BUILD["steps"])
    assert "0.55–0.65" in t and "HX-0099" in t


@pytest.mark.parametrize("mutate,msg", [
    (lambda p: p["steps"][0].update(esd="yes"), "esd"),
    (lambda p: p["steps"][2]["measure"].update(min=1.0), "min is above max"),
    (lambda p: p["steps"][1].update(on=["x"]), "unknown keys"),
    (lambda p: p["steps"].append(dict(p["steps"][0])), "duplicate"),
])
def test_bad_procedures_rejected(tmp_path, mutate, msg):
    raw = yaml.safe_load((DATA / "procedures" / "PRC-1001_harness_build.yaml").read_text())
    mutate(raw)
    f = tmp_path / "p.yaml"
    f.write_text(yaml.safe_dump(raw, allow_unicode=True))
    with pytest.raises(DataError, match=msg):
        load_procedure(f)


def test_cli(tmp_path):
    assert main(["report", "--data", str(DATA), "--out", str(tmp_path)]) == 1
    assert (tmp_path / "lab_report.md").exists() and (tmp_path / "traveler_PRC-1001.md").exists()
    assert main(["readiness", str(DATA / "procedures" / "PRC-1001_harness_build.yaml"), "T01", "--data", str(DATA)]) == 0
    assert main(["readiness", str(DATA / "procedures" / "PRC-1001_harness_build.yaml"), "T02", "--data", str(DATA)]) == 1
    assert main(["report", "--data", str(tmp_path / "nope")]) == 2
